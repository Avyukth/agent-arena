# kidneys.py — paired retroperitoneal beans, right 2–3 cm lower, hilum
# facing antero-medially, ureters + renal vessels leaving the notch.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/kidneys.py
#
# ANATOMY (ANATOMY-REFERENCE.md, body cm):
#   each 11 x 6 x 3 cm; left center (+5.5, −26, −8); right (−5.5, −28, −8)
#   T12–L3, z ≈ −8 (behind everything).
#   Style pass: muted multi-zone colour + surface vessel trees + yellow adrenal
#   caps (the Atelier tell). Caps are small hats on the poles so endocrine can
#   still own a fuller gland later.
#
# DETERMINISM: no randomness.
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
TRI_BUDGET = 2700
CM = 0.01

PARENCHYMA = "#C08078"     # dusty rose cortex
HILUM = "#D4B4AC"          # paler medulla / hilum recess
URETER = "#E8D9B4"         # cream-yellow
ARTERY = "#C48880"         # dusty rose, not fire-engine
VEIN = "#7A76A8"           # pale blue-grey / lavender
ADRENAL = "#E0C090"        # muted yellow-tan cap
TWIG = "#6B4A58"           # deep maroon surface twigs


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def count_tris(obj):
    return sum((len(p.vertices) - 2) for p in obj.data.polygons)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.objects, bpy.data.materials):
        for item in list(block):
            block.remove(item)


def mesh_from_bm(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def set_vertex_color(obj, hex_color, hilum_hex=None):
    me = obj.data
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="POINT")
    base = hex_rgb(hex_color)
    dark = hex_rgb(hilum_hex) if hilum_hex else base
    for i, v in enumerate(me.vertices):
        if hilum_hex:
            # local mesh still in kidney-local coords until we apply the place matrix;
            # after apply, colour by proximity to the medial notch via a stored flag is
            # gone — colour BEFORE placing, using local x (hilum is the −x bite).
            w = max(0.0, min(1.0, (-v.co.x - 1.4) / 1.6))
            r = base[0] * (1 - w) + dark[0] * w
            g = base[1] * (1 - w) + dark[1] * w
            b = base[2] * (1 - w) + dark[2] * w
            attr.data[i].color = (r, g, b, 1.0)
        else:
            attr.data[i].color = (base[0], base[1], base[2], 1.0)
    me.color_attributes.active_color = attr


def catmull_samples(pts, n_per_seg=12):
    pts = [Vector(p) for p in pts]
    if len(pts) < 2:
        return pts
    ext = [pts[0]] + pts + [pts[-1]]
    out = []

    def tj(ti, a, b, alpha=0.5):
        return ((b - a).length ** alpha) + ti

    def mix(pa, pb, ta, tb, t):
        if abs(tb - ta) < 1e-9:
            return pa.copy()
        return ((tb - t) / (tb - ta)) * pa + ((t - ta) / (tb - ta)) * pb

    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        steps = n_per_seg if i < len(ext) - 3 else n_per_seg + 1
        for k in range(steps):
            if i < len(ext) - 3 and k == n_per_seg:
                continue
            u = k / n_per_seg
            t = t1 + (t2 - t1) * u
            a1 = mix(p0, p1, t0, t1, t)
            a2 = mix(p1, p2, t1, t2, t)
            a3 = mix(p2, p3, t2, t3, t)
            b1 = mix(a1, a2, t0, t2, t)
            b2 = mix(a2, a3, t1, t3, t)
            out.append(mix(b1, b2, t1, t2, t))
    return out


def resample_arc(samples, n):
    if n <= 1 or len(samples) < 2:
        return samples[:n], 0.0
    acc = [0.0]
    for i in range(1, len(samples)):
        acc.append(acc[-1] + (samples[i] - samples[i - 1]).length)
    total = acc[-1] or 1.0
    out = []
    j = 0
    for i in range(n):
        s = total * i / (n - 1)
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        span = acc[j + 1] - acc[j]
        u = 0.0 if span < 1e-9 else (s - acc[j]) / span
        out.append(samples[j].lerp(samples[j + 1], u))
    return out, total


def parallel_frames(positions):
    n = len(positions)
    tangents = []
    for i in range(n):
        if i == 0:
            t = positions[1] - positions[0]
        elif i == n - 1:
            t = positions[i] - positions[i - 1]
        else:
            t = positions[i + 1] - positions[i - 1]
        tangents.append(t.normalized() if t.length > 1e-9 else Vector((0, 1, 0)))
    t0 = tangents[0]
    min_i = min(range(3), key=lambda i: abs(t0[i]))
    ref = Vector((0, 0, 0))
    ref[min_i] = 1.0
    n0 = t0.cross(ref)
    if n0.length < 1e-8:
        n0 = t0.cross(Vector((1, 0, 0)))
    n0.normalize()
    normals = [n0]
    binormals = [t0.cross(n0).normalized()]
    for i in range(1, n):
        prev, t = tangents[i - 1], tangents[i]
        axis = prev.cross(t)
        if axis.length > 1e-8:
            rot = Matrix.Rotation(prev.angle(t), 3, axis.normalized())
            ni = (rot @ normals[i - 1]).normalized()
        else:
            ni = normals[i - 1].copy()
        ni = (ni - t * ni.dot(t)).normalized()
        normals.append(ni)
        binormals.append(t.cross(ni).normalized())
    return tangents, normals, binormals


def loft_circle(pts, stations, sides, radius, name):
    samples = catmull_samples(pts, 10)
    rings, _ = resample_arc(samples, stations + 1)
    _, N, B = parallel_frames(rings)
    bm = bmesh.new()
    verts = []
    for i, P in enumerate(rings):
        ring = []
        for j in range(sides):
            a = (j / sides) * math.pi * 2.0
            r = radius if not callable(radius) else radius(i / max(1, stations), a)
            ring.append(bm.verts.new(P + N[i] * math.cos(a) * r + B[i] * math.sin(a) * r))
        verts.append(ring)
    for i in range(stations):
        for j in range(sides):
            j1 = (j + 1) % sides
            bm.faces.new((verts[i][j], verts[i][j1], verts[i + 1][j1], verts[i + 1][j]))
    c0 = bm.verts.new(rings[0])
    c1 = bm.verts.new(rings[-1])
    for j in range(sides):
        j1 = (j + 1) % sides
        bm.faces.new((c0, verts[0][j1], verts[0][j]))
        bm.faces.new((c1, verts[-1][j], verts[-1][j1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, name)


def kidney_local(p):
    """Unit ico → local cm. +y superior, +x lateral, +z anterior, hilum on −x."""
    x = p.x * 2.95
    y = p.y * 5.95
    z = p.z * 1.42
    # Deep medial hilum scoop — the bean bite everyone recognizes.
    h = Vector((-2.35, 0.05, 0.45))
    d2 = (x - h.x) ** 2 + (y - h.y) ** 2 * 0.55 + (z - h.z) ** 2
    g = math.exp(-d2 / (1.35 ** 2))
    x += 1.85 * g
    z *= 1.0 - 0.35 * g
    y *= 1.0 - 0.08 * g
    # C-curve so it reads as a bean, not a flat ellipse.
    k = 0.070
    th = y * k
    c, s = math.cos(th), math.sin(th)
    x, y = x * c - y * s, x * s + y * c
    # Flatten superior pole so the yellow cap can sit on it.
    if y > 4.45:
        y = 4.45 + (y - 4.45) * 0.28
    pole = min(1.0, abs(y) / 5.7)
    x *= 1.0 - 0.14 * pole * pole
    z *= 1.0 - 0.10 * pole * pole
    return Vector((x, y, z))


def build_kidney_mesh(name):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        v.co = kidney_local(v.co)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, name)


def place_kidney(obj, side):
    """side = +1 left (anatomical +x), −1 right. Right sits 2 cm lower."""
    # Local hilum points −x. Left: rotate so it faces anteromedial (−x, +z).
    # Right: mirror X so hilum points +x, then the opposite yaw.
    # Extra yaw so the hilum faces the viewer from the front, not just the spine.
    if side > 0:
        obj.location = (5.5, -26.0, -8.0)
        obj.rotation_euler = (math.radians(-14.0), math.radians(42.0), math.radians(10.0))
    else:
        obj.scale.x = -1.0
        obj.location = (-5.5, -28.0, -8.0)
        obj.rotation_euler = (math.radians(-14.0), math.radians(-42.0), math.radians(-10.0))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # Mirroring flips winding — fix so normals point out.
    if side < 0:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
    return obj


def hilum_world(side):
    """Approximate hilum after place_kidney — used to aim the tubes."""
    if side > 0:
        return Vector((3.4, -26.1, -6.3))
    return Vector((-3.4, -28.1, -6.3))


def build_tubes():
    objs = []
    # Ureters: illustration-thick (Ø ~0.7 cm) so they read at this budget.
    # Spec is 4 mm; a 4 mm thread vanishes at body scale.
    for side, name in ((+1, "UreterL"), (-1, "UreterR")):
        h = hilum_world(side)
        sx = 1.0 if side > 0 else -1.0
        pts = [
            (h.x, h.y - 0.4, h.z - 0.2),
            (sx * 4.0, -30.0, -7.0),
            (sx * 3.0, -40.0, -5.0),
            (sx * 1.5, -48.0, 2.0),
        ]
        objs.append(loft_circle(pts, 12, 6, 0.35, name))
        set_vertex_color(objs[-1], URETER)

    # Short midline trunks so the renal vessels have somewhere to plug in
    # (aorta posterior, IVC slightly right and anterior).
    aorta = loft_circle([(0.0, -23.8, -6.7), (0.0, -29.2, -6.7)], 5, 6, 0.70, "AortaStub")
    set_vertex_color(aorta, ARTERY)
    objs.append(aorta)
    ivc = loft_circle([(-1.5, -24.2, -5.5), (-1.5, -29.4, -5.5)], 5, 6, 0.85, "IVCStub")
    set_vertex_color(ivc, VEIN)
    objs.append(ivc)

    # Renal artery (Ø 0.8) and vein (Ø 1.2), stacked front-to-back at the hilum.
    # Vein anterior, artery middle; ureter already posterior-inferior.
    for side, suffix in ((+1, "L"), (-1, "R")):
        h = hilum_world(side)
        aorta = Vector((0.0, h.y + 0.2, -6.6))
        ivc = Vector((-1.4, h.y + 0.6, -5.4))
        art = loft_circle(
            [(aorta.x, aorta.y, aorta.z), (h.x * 0.55, h.y, h.z - 0.15), (h.x, h.y, h.z)],
            6, 6, 0.40, "Artery" + suffix,
        )
        set_vertex_color(art, ARTERY)
        vein_start = ivc if side > 0 else Vector((-1.0, h.y + 0.5, -5.5))
        vein = loft_circle(
            [(vein_start.x, vein_start.y, vein_start.z),
             (h.x * 0.5, h.y + 0.15, h.z + 0.35),
             (h.x, h.y + 0.1, h.z + 0.45)],
            6, 6, 0.55, "Vein" + suffix,
        )
        set_vertex_color(vein, VEIN)
        objs.extend([art, vein])

    # Short curved trees hugging the anterior face — not spikes into space.
    for side, suffix in ((+1, "L"), (-1, "R")):
        h = hilum_world(side)
        sx = 1.0 if side > 0 else -1.0
        cy = -26.0 if side > 0 else -28.0
        far = [
            Vector((sx * 5.9, cy + 1.8, -5.9)),
            Vector((sx * 6.4, cy + 0.1, -5.7)),
            Vector((sx * 5.8, cy - 1.8, -5.9)),
        ]
        for i, far_pt in enumerate(far):
            tip = h.lerp(far_pt, 0.58)
            mid = h.lerp(tip, 0.5)
            mid.z = max(mid.z, h.z) + 0.45
            obj = loft_circle([h, mid, tip], 6, 5, 0.12, f"SurfVein{suffix}{i}")
            set_vertex_color(obj, VEIN)
            objs.append(obj)
    return objs


def build_adrenal(side):
    """Small yellow-tan cap on the upper pole. Pyramid-ish, not a full gland."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        y = v.co.y
        flare = 0.50 + 0.50 * (1.0 - (y + 1.0) / 2.0)
        v.co.x *= 2.15 * flare
        v.co.z *= 0.72 * flare
        v.co.y *= 1.05
        if v.co.y < -0.25:
            v.co.y = -0.25 + (v.co.y + 0.25) * 0.2
    obj = mesh_from_bm(bm, "AdrenalL" if side > 0 else "AdrenalR")
    if side > 0:
        obj.location = (5.2, -21.4, -8.4)
        obj.rotation_euler = (math.radians(14.0), math.radians(-10.0), math.radians(-8.0))
    else:
        obj.location = (-5.2, -23.4, -8.4)
        obj.rotation_euler = (math.radians(14.0), math.radians(10.0), math.radians(8.0))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    set_vertex_color(obj, ADRENAL)
    return obj


def print_bbox(obj, tag):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    print(
        f"[{tag}] bbox cm  x=[{lo.x:.1f},{hi.x:.1f}] ({hi.x - lo.x:.1f})  "
        f"y=[{lo.y:.1f},{hi.y:.1f}] ({hi.y - lo.y:.1f})  "
        f"z=[{lo.z:.1f},{hi.z:.1f}] ({hi.z - lo.z:.1f})"
    )


def join_and_budget(bodies, extras):
    extra_tris = sum(count_tris(o) for o in extras)
    room = max(900, TRI_BUDGET - extra_tris)
    each = room / max(1, len(bodies))
    for b in bodies:
        n = count_tris(b)
        if n > each:
            bpy.ops.object.select_all(action="DESELECT")
            b.select_set(True)
            bpy.context.view_layer.objects.active = b
            dec = b.modifiers.new("Decimate", "DECIMATE")
            dec.ratio = each / n
            bpy.ops.object.modifier_apply(modifier=dec.name)
            print(f"[kidneys] body decimate {n} → {count_tris(b)}")
    parts = bodies + extras
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    root = parts[0]
    print(f"[kidneys] joined tris={count_tris(root)}")
    for poly in root.data.polygons:
        poly.use_smooth = True
    return root


def export(obj):
    obj.scale = (CM, CM, CM)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(os.path.join(OUT_DIR, "kidneys.glb"))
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
    print(f"[kidneys] EXPORTED {out} ({os.path.getsize(out)} bytes, {count_tris(obj)} tris)")


def main():
    clear_scene()
    left = build_kidney_mesh("KidneyL")
    set_vertex_color(left, PARENCHYMA, hilum_hex=HILUM)
    place_kidney(left, +1)
    print_bbox(left, "kidney-L")

    right = build_kidney_mesh("KidneyR")
    set_vertex_color(right, PARENCHYMA, hilum_hex=HILUM)
    place_kidney(right, -1)
    print_bbox(right, "kidney-R")

    tubes = build_tubes()
    adrenals = [build_adrenal(+1), build_adrenal(-1)]
    root = join_and_budget([left, right], adrenals + tubes)
    print_bbox(root, "kidneys-joined")
    export(root)


if __name__ == "__main__":
    main()
