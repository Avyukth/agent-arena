# organkit.py — shared, deterministic Blender helpers for the organ build scripts.
#
# OWNER: cod-E (immune / endocrine / reproductive + the loader).
#
# Everything here is a pure function of its arguments. There is no `random`, no clock and no
# scene state carried between calls, so `Blender --background --python <organ>.py` produces a
# byte-identical mesh every run (BUILD-NOTES-3D.md section 12.7).
#
# COORDINATE FRAME — this is the part that is easy to get wrong.
#   BUILD-NOTES section 12.2 fixes the *body* frame as
#       +x = anatomical LEFT,  +y = superior,  +z = anterior,  units cm.
#   Blender is Z-up, and the glTF exporter's `export_yup=True` maps
#       blender (bx, by, bz)  ->  gltf (bx, bz, -by).
#   So to land the body frame in the exported file we must build with
#       bx = x_left,   by = -z_anterior,   bz = y_superior
#   which is exactly what `B()` does. Build everything through `B()` and the .glb comes out
#   in the documented body frame. (heart.py does NOT do this — see the note in that script's
#   sibling report; its glb is rotated a quarter turn about x.)
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

CM = 0.01  # scene units per centimetre (BUILD-NOTES 12.2)

OUT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
)


# --------------------------------------------------------------------------------------- frame

def B(x, y, z):
    """Body frame (left, superior, anterior) in cm -> Blender world (Z-up) in cm."""
    return Vector((float(x), -float(z), float(y)))


def Bpath(points):
    return [B(*p) for p in points]


# --------------------------------------------------------------------------------------- scene

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.metaballs, bpy.data.curves,
                  bpy.data.objects, bpy.data.materials):
        for item in list(block):
            block.remove(item)


def _link(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


# ---------------------------------------------------------------------------------- primitives

def ellipsoid(name, center, radii, subdiv=2, rot=None, deform=None):
    """Icosphere scaled to `radii` (cm half-axes) in a local frame, optionally rotated by the
    3x3 `rot` matrix, then translated to `center` (a Blender-space Vector, i.e. use B()).

    `deform(co)` runs in the LOCAL unit-sphere-scaled frame before rotation, so shape edits
    stay independent of where the organ sits in the body.
    """
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        v.co.x *= radii[0]
        v.co.y *= radii[1]
        v.co.z *= radii[2]
    if deform is not None:
        for v in bm.verts:
            v.co = deform(v.co.copy())
    if rot is not None:
        for v in bm.verts:
            v.co = rot @ v.co
    for v in bm.verts:
        v.co += center
    return _link(name, bm)


def bean(name, center, radii, rot=None, dent=0.42, u=6, v=4):
    """A lymph-node bean: a small low-poly ellipsoid with one side dimpled (the hilum).
    Cheap on purpose — a node is a centimetre across and there will be dozens of them."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for vert in bm.verts:
        c = vert.co
        # hilum: pull the +x cap inward with a smooth falloff so the bean gets a kidney dimple
        f = max(0.0, c.x)
        vert.co = Vector((c.x - dent * f * f * f, c.y, c.z))
        vert.co.x *= radii[0]
        vert.co.y *= radii[1]
        vert.co.z *= radii[2]
    if rot is not None:
        for vert in bm.verts:
            vert.co = rot @ vert.co
    for vert in bm.verts:
        vert.co += center
    return _link(name, bm)


def _frames(path, up):
    """Per-station orthonormal frames built from a FIXED reference up vector. Unlike true
    Frenet frames this cannot twist or flip at inflections, and it keeps the loft profile's
    two axes pointing at predictable anatomical directions (needed for flattened organs
    like the pancreas)."""
    n = len(path)
    tangents = []
    for i in range(n):
        if i == 0:
            t = path[1] - path[0]
        elif i == n - 1:
            t = path[-1] - path[-2]
        else:
            t = path[i + 1] - path[i - 1]
        tangents.append(t.normalized())
    frames = []
    for t in tangents:
        u = up
        if abs(t.dot(u)) > 0.985:
            u = Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        b = t.cross(u).normalized()
        nrm = b.cross(t).normalized()
        frames.append((t, nrm, b))
    return frames


def loft(name, path, radii, sides=8, profile=(1.0, 1.0), up=None, caps=True,
         closed=False, bump=None):
    """Sweep an ellipse of varying radius along a poly path. `profile` scales the ring along
    (frame-normal, frame-binormal); with `up` fixed that means (vertical, horizontal) for a
    roughly horizontal path — which is how the pancreas gets its flattened cross-section.

    `bump(i, k, r)` optionally perturbs the radius per (station, ring index) — used for the
    pancreas's lobulation. It must be a pure function; no randomness.
    """
    up = Vector((0.0, 0.0, 1.0)) if up is None else up.normalized()
    pts = list(path)
    if closed:
        pts = pts + [pts[0]]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    elif closed and len(radii) == len(path):
        radii = list(radii) + [radii[0]]
    frames = _frames(pts, up)

    bm = bmesh.new()
    rings = []
    n = len(pts) if not closed else len(pts) - 1
    for i in range(n):
        t, nrm, b = frames[i]
        r = radii[i]
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            rr = r if bump is None else bump(i, k, r)
            off = nrm * (math.cos(a) * rr * profile[0]) + b * (math.sin(a) * rr * profile[1])
            ring.append(bm.verts.new(pts[i] + off))
        rings.append(ring)
    bm.verts.ensure_lookup_table()

    span = n if closed else n - 1
    for i in range(span):
        a, c = rings[i], rings[(i + 1) % n]
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((a[k], a[k2], c[k2], c[k]))
    if caps and not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bm.normal_update()
    return _link(name, bm)


def grid_surface(name, nu, nv, fn, thickness=0.0):
    """A parametric quad sheet: fn(u, v) -> Vector, u,v in [0,1]. Optionally solidified into
    a plate of `thickness` cm. This is how the iliac wings get their curved-blade silhouette
    without a boolean."""
    bm = bmesh.new()
    verts = []
    for i in range(nu + 1):
        row = []
        for j in range(nv + 1):
            row.append(bm.verts.new(fn(i / nu, j / nv)))
        verts.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]))
    bm.normal_update()
    obj = _link(name, bm)
    if thickness > 0.0:
        mod = obj.modifiers.new("Solidify", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = 0.0
        apply_modifiers(obj)
    return obj


def metaballs(name, elements, resolution=0.12, render_resolution=0.14):
    """Fuse overlapping field sources into one continuous surface. Radii must stay TIGHT
    relative to their spacing and stiffness high, or every lobe melts into a single blob
    (BUILD-NOTES 12.11, trap 4)."""
    mb = bpy.data.metaballs.new(name + "Meta")
    mb.resolution = resolution
    mb.render_resolution = render_resolution
    obj = bpy.data.objects.new(name + "Meta", mb)
    bpy.context.collection.objects.link(obj)
    for loc, radius, stiffness in elements:
        el = mb.elements.new()
        el.co = loc
        el.radius = radius
        el.stiffness = stiffness
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(obj, do_unlink=True)
    out = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(out)
    return out


# -------------------------------------------------------------------------------------- colour

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_linear(h):
    """'#5E2A38' -> linear RGB, which is what glTF COLOR_0 (and three.js vertexColors) wants."""
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def paint(obj, hex_color):
    """Bake a flat per-vertex colour. Painting BEFORE the join is what lets one merged mesh
    carry a dark-purple spleen, pink-grey thymus and green lymphatics in a single draw call."""
    r, g, b = hex_linear(hex_color)
    me = obj.data
    attr = me.color_attributes.get("Col")
    if attr is None:
        attr = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT")
    for d in attr.data:
        d.color = (r, g, b, 1.0)
    return obj


# ----------------------------------------------------------------------------------- finishing

def apply_modifiers(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)                      # SELECTED, not merely active (trap 2)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def join(objs, name):
    target = objs[0]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = target
    if len(objs) > 1:
        bpy.ops.object.join()
    target.name = name
    return target


def finish(obj, tri_budget, out_name, smooth_angle=math.radians(38.0), label=None):
    """Weld, shade, decimate only if we actually overshoot, scale cm -> scene units, export."""
    label = label or out_name
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(obj.data)
    bm.free()

    before = tri_count(obj)
    print(f"[{label}] built {before} triangles")

    if before > tri_budget:
        dec = obj.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = tri_budget / float(before)
        apply_modifiers(obj)
        print(f"[{label}] decimated {before} -> {tri_count(obj)} triangles "
              f"(budget {tri_budget})")
    else:
        print(f"[{label}] under budget {tri_budget}, no decimation")

    for poly in obj.data.polygons:
        poly.use_smooth = True
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=smooth_angle)
    except Exception as exc:  # older/newer API: smooth-everything is an acceptable fallback
        print(f"[{label}] shade_smooth_by_angle unavailable ({exc}); flat-angle split skipped")

    obj.scale = (CM, CM, CM)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def export(obj, out_name, label=None):
    label = label or out_name
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, out_name + ".glb")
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
        export_vertex_color="ACTIVE",
        export_active_vertex_color_when_no_material=True,
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
        export_draco_color_quantization=10,
    )
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    # report the extent back in the BODY frame so it can be checked against the reference
    print(f"[{label}] body-frame extent cm: "
          f"x {lo.x / CM:+.1f}..{hi.x / CM:+.1f}  "
          f"y {lo.z / CM:+.1f}..{hi.z / CM:+.1f}  "
          f"z {-hi.y / CM:+.1f}..{-lo.y / CM:+.1f}")
    print(f"[{label}] EXPORTED {out} ({os.path.getsize(out)} bytes, "
          f"{tri_count(obj)} triangles)")
    return out


def rot_from_axis(axis, up=Vector((0.0, 0.0, 1.0))):
    """3x3 matrix taking local +x onto `axis` (used to lay an ellipsoid along an organ's own
    long axis, e.g. the spleen along rib 10)."""
    x = Vector(axis).normalized()
    if abs(x.dot(up)) > 0.98:
        up = Vector((1.0, 0.0, 0.0))
    z = x.cross(up).normalized()
    y = z.cross(x).normalized()
    return Matrix((
        (x.x, y.x, z.x),
        (x.y, y.y, z.y),
        (x.z, y.z, z.z),
    ))


def place(obj, rot=None, offset=None, scale=None):
    """Transform an object's vertices in place. Building a shape in a clean local frame and
    then placing it beats trying to reason about loft frames in the body frame."""
    for v in obj.data.vertices:
        c = v.co.copy()
        if scale is not None:
            c = Vector((c.x * scale[0], c.y * scale[1], c.z * scale[2]))
        if rot is not None:
            c = rot @ c
        if offset is not None:
            c = c + offset
        v.co = c
    return obj


def basis(e1, e3):
    """Orthonormal Blender-space basis with local +x -> e1 and local +z -> e3 (orthogonalised
    against e1). Columns are the images of the local axes."""
    x = Vector(e1).normalized()
    z = Vector(e3)
    z = (z - x * z.dot(x)).normalized()
    y = z.cross(x).normalized()
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))


def catmull(points, per_segment=4):
    """Centripetal-ish Catmull-Rom resample of a control polyline. Loft paths need enough
    stations to read as a smooth organ (the pancreas) without the author hand-typing 20 of
    them; uniform Catmull-Rom is fine here because none of these paths turn tightly."""
    pts = [Vector(p) for p in points]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for s in range(per_segment):
            t = s / per_segment
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t
                              + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def resample_radii(radii, per_segment=4):
    """Match a control-point radius list to the station count `catmull` produces."""
    out = []
    for i in range(len(radii) - 1):
        for s in range(per_segment):
            t = s / per_segment
            out.append(radii[i] * (1.0 - t) + radii[i + 1] * t)
    out.append(radii[-1])
    return out


def catmull_closed(points, per_segment=4):
    """Cyclic Catmull-Rom: a smooth CLOSED loop through the control points. The pelvic brim is
    a ring, and stitching a smooth loop out of the open version leaves a corner at the seam."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(per_segment):
            t = s / per_segment
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t
                              + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


def resample_radii_closed(radii, per_segment=4):
    n = len(radii)
    out = []
    for i in range(n):
        for s in range(per_segment):
            t = s / per_segment
            out.append(radii[i] * (1.0 - t) + radii[(i + 1) % n] * t)
    return out


def bezier2(p0, p1, p2, t):
    u = 1.0 - t
    return Vector(p0) * (u * u) + Vector(p1) * (2.0 * u * t) + Vector(p2) * (t * t)


# --------------------------------------------------------------- multi-zone colour + cavity

def lerp_rgb(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] * (1.0 - t) + b[i] * t for i in range(3))


def _as_rgb(c):
    return hex_linear(c) if isinstance(c, str) else c


def paint_fn(obj, fn):
    """Per-vertex colour from a PURE function of the vertex position (Blender cm, local to the
    object as it stands now). This is how one part gets more than one material zone — a hilum
    darker than the parenchyma, a fat pad paler than the muscle — without splitting the mesh
    and paying an extra draw call.

    `fn(co)` may return a '#rrggbb' string or a linear rgb triple.
    """
    me = obj.data
    attr = me.color_attributes.get("Col")
    if attr is None:
        attr = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT")
    for v in me.vertices:
        r, g, b = _as_rgb(fn(v.co))
        attr.data[v.index].color = (r, g, b, 1.0)
    return obj


def shade_cavity(obj, strength=0.42, floor=0.5, bias=2.0):
    """Darken concave regions in the baked vertex colours — the dark-sulci trick from the
    modelling guide, generalised. A shallow groove that would otherwise disappear under diffuse
    light (the spleen's notches, the thymic cleft, the pancreas's lobulation, the recesses
    around a joint) reads deep once its valleys carry their own shadow.

    Concavity is estimated per vertex as the component, along the vertex normal, of the offset
    to its neighbours' centroid, normalised by mean edge length: positive is a valley, negative
    a ridge. Cheap, local, and free at render time — there is no texture space at this budget.
    """
    me = obj.data
    attr = me.color_attributes.get("Col")
    if attr is None:
        return obj
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    for v in bm.verts:
        if not v.link_edges:
            continue
        acc = Vector((0.0, 0.0, 0.0))
        span = 0.0
        for e in v.link_edges:
            other = e.other_vert(v)
            acc += other.co
            span += (other.co - v.co).length
        n = len(v.link_edges)
        span = (span / n) or 1.0
        valley = ((acc / n) - v.co).dot(v.normal) / span
        k = max(0.0, min(1.0, valley * bias))
        f = max(floor, 1.0 - strength * k)
        col = attr.data[v.index].color
        attr.data[v.index].color = (col[0] * f, col[1] * f, col[2] * f, col[3])
    bm.free()
    return obj
