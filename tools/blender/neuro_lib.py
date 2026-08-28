# neuro_lib.py — shared, deterministic mesh helpers for brain / nervous / DNA.
# No randomness. Same inputs always produce the same mesh.
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

CM = 0.01


def u32(n):
    return n & 0xFFFFFFFF


def imul(a, b):
    prod = (int(a) * int(b)) & 0xFFFFFFFF
    return prod - 0x100000000 if prod >= 0x80000000 else prod


def make_noise3d(seed):
    """Value noise matching ORGAN-MODELING-GUIDE §7 (32-bit hashes, fade/lerp)."""

    def hash_cell(x, y, z):
        n = imul(x, 0x27D4EB2D) ^ imul(y, 0x165667B1) ^ imul(z, 0x9E3779B1) ^ seed
        n = u32(n)
        n = imul(n ^ (n >> 15), 0x85EBCA6B)
        n = u32(n)
        n ^= n >> 13
        return u32(n) / 4294967296.0

    def lerp(a, b, t):
        return a + (b - a) * t

    def fade(t):
        return t * t * (3.0 - 2.0 * t)

    def noise(x, y, z):
        xi = math.floor(x)
        yi = math.floor(y)
        zi = math.floor(z)
        u = fade(x - xi)
        v = fade(y - yi)
        w = fade(z - zi)
        return lerp(
            lerp(
                lerp(hash_cell(xi, yi, zi), hash_cell(xi + 1, yi, zi), u),
                lerp(hash_cell(xi, yi + 1, zi), hash_cell(xi + 1, yi + 1, zi), u),
                v,
            ),
            lerp(
                lerp(hash_cell(xi, yi, zi + 1), hash_cell(xi + 1, yi, zi + 1), u),
                lerp(hash_cell(xi, yi + 1, zi + 1), hash_cell(xi + 1, yi + 1, zi + 1), u),
                v,
            ),
            w,
        )

    return noise


def ridged_fbm(noise, x, y, z, octaves=4, lac=2.15, gain=0.55):
    total = 0.0
    amp = 0.5
    f = 1.0
    for _ in range(octaves):
        n = noise(x * f, y * f, z * f)
        r = 1.0 - abs(2.0 * n - 1.0)
        total += r * r * amp
        f *= lac
        amp *= gain
    return total


def hex_rgb(h):
    return ((h >> 16) & 255) / 255.0, ((h >> 8) & 255) / 255.0, (h & 255) / 255.0


def lerp_rgb(a, b, t):
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def count_tris(obj):
    return sum((len(p.vertices) - 2) for p in obj.data.polygons)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.metaballs, bpy.data.objects, bpy.data.curves, bpy.data.materials):
        for item in list(block):
            block.remove(item)


def bm_with_color():
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Color")
    return bm, layer


def mesh_from_bm(bm, name):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mesh.color_attributes:
        mesh.color_attributes.active_color = mesh.color_attributes[0]
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    return obj


def set_constant_color(bm, layer, rgb):
    col = (rgb[0], rgb[1], rgb[2], 1.0)
    for v in bm.verts:
        v[layer] = col


def parallel_frames(points):
    npts = len(points)
    tangents = []
    for i in range(npts):
        if i == 0:
            t = points[1] - points[0]
        elif i == npts - 1:
            t = points[i] - points[i - 1]
        else:
            t = points[i + 1] - points[i - 1]
        if t.length < 1e-10:
            t = Vector((0.0, 1.0, 0.0))
        tangents.append(t.normalized())
    t0 = tangents[0]
    helper = Vector((0.0, 0.0, 1.0)) if abs(t0.dot(Vector((0.0, 1.0, 0.0)))) < 0.92 else Vector((1.0, 0.0, 0.0))
    normal = t0.cross(helper).normalized()
    binormal = t0.cross(normal).normalized()
    normals = [normal.copy()]
    binormals = [binormal.copy()]
    for i in range(1, npts):
        t_prev = tangents[i - 1]
        t_cur = tangents[i]
        axis = t_prev.cross(t_cur)
        if axis.length > 1e-8:
            rot = Matrix.Rotation(t_prev.angle(t_cur), 3, axis.normalized())
            normal = rot @ normal
        normal = (normal - t_cur * normal.dot(t_cur)).normalized()
        binormal = t_cur.cross(normal).normalized()
        normals.append(normal.copy())
        binormals.append(binormal.copy())
    return tangents, normals, binormals


def resample_arc(points, radii, n):
    pts = [Vector(p) if not isinstance(p, Vector) else p.copy() for p in points]
    if isinstance(radii, (int, float)):
        radii = [float(radii)] * len(pts)
    lengths = [0.0]
    for i in range(1, len(pts)):
        lengths.append(lengths[-1] + (pts[i] - pts[i - 1]).length)
    total = lengths[-1] if lengths[-1] > 1e-9 else 1.0
    out_p, out_r = [], []
    for i in range(n):
        d = total * i / max(1, n - 1)
        j = 0
        while j < len(lengths) - 2 and lengths[j + 1] < d:
            j += 1
        span = lengths[j + 1] - lengths[j]
        f = 0.0 if span < 1e-12 else (d - lengths[j]) / span
        out_p.append(pts[j].lerp(pts[j + 1], f))
        out_r.append(radii[j] * (1.0 - f) + radii[j + 1] * f)
    return out_p, out_r


def catmull_points(points, n):
    pts = [Vector(p) if not isinstance(p, Vector) else p.copy() for p in points]
    if len(pts) < 2:
        return pts
    ext = [pts[0]] + pts + [pts[-1]]
    segs = len(pts) - 1
    out = []
    for i in range(n):
        t = i / max(1, n - 1)
        u = t * segs
        seg = min(int(u), segs - 1)
        f = u - seg
        p0, p1, p2, p3 = ext[seg], ext[seg + 1], ext[seg + 2], ext[seg + 3]
        f2 = f * f
        f3 = f2 * f
        out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * f + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3))
    return out


def add_loft(bm, layer, points, radii, sides=8, color=(1, 1, 1), rx=1.0, ry=1.0, cap=True, twists=None):
    """Append a capped tube to `bm`. `rx`/`ry` scale the N/B ellipse (ribbon when unequal)."""
    pts = [Vector(p) if not isinstance(p, Vector) else p.copy() for p in points]
    if isinstance(radii, (int, float)):
        radii = [float(radii)] * len(pts)
    if len(pts) < 2:
        return
    tangents, normals, binormals = parallel_frames(pts)
    rings = []
    rgba = (color[0], color[1], color[2], 1.0)
    for i, p in enumerate(pts):
        n = normals[i]
        b = binormals[i]
        if twists:
            rot = Matrix.Rotation(twists[i], 3, tangents[i])
            n = rot @ n
            b = rot @ b
        ring = []
        r = radii[i]
        for j in range(sides):
            a = (j / sides) * math.tau
            offset = n * (math.cos(a) * r * rx) + b * (math.sin(a) * r * ry)
            v = bm.verts.new(p + offset)
            v[layer] = rgba
            ring.append(v)
        rings.append(ring)
    bm.verts.ensure_lookup_table()
    for i in range(len(pts) - 1):
        for j in range(sides):
            j1 = (j + 1) % sides
            a = rings[i][j]
            bb = rings[i][j1]
            c = rings[i + 1][j1]
            d = rings[i + 1][j]
            try:
                bm.faces.new((a, bb, c, d))
            except ValueError:
                pass
    if cap:
        c0 = bm.verts.new(pts[0])
        c0[layer] = rgba
        c1 = bm.verts.new(pts[-1])
        c1[layer] = rgba
        for j in range(sides):
            j1 = (j + 1) % sides
            try:
                bm.faces.new((c0, rings[0][j1], rings[0][j]))
            except ValueError:
                pass
            try:
                bm.faces.new((c1, rings[-1][j], rings[-1][j1]))
            except ValueError:
                pass


def add_box_rung(bm, layer, a, b, up, width, height, color):
    """A flattened rectangular rung from point a to b (DNA base pair)."""
    a = Vector(a)
    b = Vector(b)
    axis = b - a
    if axis.length < 1e-8:
        return
    t = axis.normalized()
    u = Vector(up)
    u = (u - t * u.dot(t))
    if u.length < 1e-8:
        u = t.cross(Vector((0, 1, 0)))
        if u.length < 1e-8:
            u = t.cross(Vector((1, 0, 0)))
    u.normalize()
    v = t.cross(u).normalized()
    hw, hh, hl = width * 0.5, height * 0.5, 0.0
    # eight corners: a-end and b-end
    corners = []
    rgba = (color[0], color[1], color[2], 1.0)
    for end in (a, b):
        for su in (-hw, hw):
            for sv in (-hh, hh):
                vert = bm.verts.new(end + u * su + v * sv)
                vert[layer] = rgba
                corners.append(vert)
    # indices: 0..3 at a, 4..7 at b; order su,sv = (-,-),(-,+),(+,-),(+,+)
    # remap to a cleaner cube
    # 0: a -u -v, 1: a -u +v, 2: a +u -v, 3: a +u +v
    # 4: b -u -v, 5: b -u +v, 6: b +u -v, 7: b +u +v
    F = [
        (0, 2, 3, 1),  # a cap
        (4, 5, 7, 6),  # b cap
        (0, 1, 5, 4),  # -u
        (2, 6, 7, 3),  # +u
        (0, 4, 6, 2),  # -v
        (1, 3, 7, 5),  # +v
    ]
    for f in F:
        try:
            bm.faces.new(tuple(corners[i] for i in f))
        except ValueError:
            pass


def shade_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def apply_body_transform(obj, location_cm, rotation_xyz_deg=(0, 0, 0), scale_cm=True):
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_xyz_deg)
    obj.location = (location_cm[0] * CM, location_cm[1] * CM, location_cm[2] * CM)
    if scale_cm:
        obj.scale = (CM, CM, CM)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def decimate_to(obj, tri_budget):
    tris = count_tris(obj)
    print(f"[{obj.name}] before decimate: {tris} triangles")
    if tris <= tri_budget:
        return tris
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    dec = obj.modifiers.new("Decimate", "DECIMATE")
    dec.ratio = min(1.0, tri_budget / max(1, tris))
    bpy.ops.object.modifier_apply(modifier=dec.name)
    after = count_tris(obj)
    print(f"[{obj.name}] after decimate: {after} triangles")
    shade_smooth(obj)
    return after


def join_objects(active, others):
    bpy.ops.object.select_all(action="DESELECT")
    active.select_set(True)
    for o in others:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active
    if others:
        bpy.ops.object.join()
    shade_smooth(active)
    return active


def export_glb(obj, filename):
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.abspath(os.path.join(out_dir, filename))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=False,
        export_materials="NONE",
        export_yup=True,
        export_vertex_color="ACTIVE",
        export_active_vertex_color_when_no_material=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
        export_draco_color_quantization=10,
    )
    size = os.path.getsize(out)
    print(f"[{obj.name}] EXPORTED {out} ({size} bytes, {count_tris(obj)} tris)")
    return out


def render_look(out_prefix, views=4, vertex_color=True, single=(0.72, 0.22, 0.20)):
    """Workbench turntable so we can LOOK at the mesh (silhouette + optional vertex color)."""
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    ctr = (lo + hi) / 2
    span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) or 1.0
    target = bpy.data.objects.new("LookTarget", None)
    target.location = ctr
    bpy.context.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("LookCam")
    cam = bpy.data.objects.new("LookCam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.studio_light = "Default"
    shading.color_type = "VERTEX" if vertex_color else "SINGLE"
    shading.single_color = single
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.curvature_ridge_factor = 1.0
    shading.curvature_valley_factor = 1.0
    shading.show_shadows = True
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    # Orbit around +y (superior) so front/side/back are the anatomical views.
    poses = []
    for i in range(views):
        ang = math.tau * i / views
        d = span * 2.4
        poses.append(ctr + Vector((math.sin(ang) * d, span * 0.18, math.cos(ang) * d)))
    poses.append(ctr + Vector((0.08 * span, span * 2.6, 0.04 * span)))  # from above
    poses.append(ctr + Vector((span * 2.5, span * 0.12, 0.0)))  # anatomical left
    labels = [f"-{i}" for i in range(views)] + ["-top", "-left"]
    os.makedirs(os.path.dirname(os.path.abspath(out_prefix + ".png")) or ".", exist_ok=True)
    for pose, label in zip(poses, labels):
        cam.location = pose
        path = out_prefix + label + ".png"
        scene.render.filepath = os.path.abspath(path)
        bpy.ops.render.render(write_still=True)
        print(f"[look] wrote {path}")
