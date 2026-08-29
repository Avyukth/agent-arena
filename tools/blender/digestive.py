# digestive.py — J-stomach + haustra-lumped colon FRAME around thin SI coils.
# The torus knot is gone. Recognition is the fat lumpy frame around sausages.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/digestive.py
#
# ANATOMY (ANATOMY-REFERENCE.md, body cm):
#   stomach J in LUQ, fundus (+8, −15, 0), pylorus (−3, −24, +2)
#   SI Ø 2.8, 14–18 loops in a disc at (0, −33, +4)
#   colon Ø 6, haustra, cecum → ascending → hepatic → transverse (sags) →
#   splenic (higher) → descending → sigmoid → rectum
#
# DETERMINISM: no randomness. Serpentine SI uses only closed-form trig.
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
TRI_BUDGET = 8500  # stomach 2k + intestines 6.5k
CM = 0.01

STOMACH = "#D4A090"          # warm dusty salmon — distinct from the frame
STOMACH_PALE = "#E0C4B6"
SMALL = "#C07068"            # deeper dusty rose coils
COLON = "#E0C8BE"            # paler pink-beige frame
COLON_VALLEY = "#C8A098"
COLON_TENIA = "#F0E4D4"      # cream tenia coli
ESOPHAGUS = "#B0908C"
MESENTERY = "#D4C090"        # gold mesenteric threads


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


def set_vertex_color(obj, hex_color):
    me = obj.data
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="POINT")
    r, g, b = hex_rgb(hex_color)
    col = (r, g, b, 1.0)
    for i in range(len(me.vertices)):
        attr.data[i].color = col
    me.color_attributes.active_color = attr


def catmull_samples(pts, n_per_seg=14):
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
        for k in range(n_per_seg):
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
        if i == len(ext) - 3:
            out.append(p2.copy())
    return out


def resample_arc(samples, n):
    if n <= 1 or len(samples) < 2:
        return list(samples[:n]), 0.0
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


def align_greater(N, B, T, preferred):
    """Rotate the N/B pair so a=0 points at `preferred` (stomach greater curve)."""
    v = preferred - T * preferred.dot(T)
    if v.length < 1e-8:
        return N, B
    v.normalize()
    w = T.cross(v).normalized()
    return v, w


def lerp_rgb(a, b, u):
    u = max(0.0, min(1.0, u))
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)


def colon_color(t, a, s, length):
    tenia = max(0.0, math.cos(3.0 * a)) ** 2
    ring = abs(math.sin(math.pi * s / 2.0))
    rgb = lerp_rgb(hex_rgb(COLON_VALLEY), hex_rgb(COLON), 0.45 + 0.55 * ring)
    return lerp_rgb(rgb, hex_rgb(COLON_TENIA), 0.55 * tenia)


def stomach_color(t, a, s, length):
    g = 0.5 + 0.5 * math.cos(a)  # 1 at greater curve
    return lerp_rgb(hex_rgb(STOMACH_PALE), hex_rgb(STOMACH), g)


def loft(pts, stations, sides, profile, name, preferred=None, color_fn=None, hex_color=None):
    samples = catmull_samples(pts, 16)
    rings, length = resample_arc(samples, stations + 1)
    T, N, B = parallel_frames(rings)
    bm = bmesh.new()
    verts = []
    meta = []
    for i, P in enumerate(rings):
        t = i / max(1, stations)
        s = t * length
        n, b = N[i], B[i]
        if preferred is not None:
            pref = preferred(t) if callable(preferred) else preferred
            n, b = align_greater(n, b, T[i], pref)
        ring = []
        for j in range(sides):
            a = (j / sides) * math.pi * 2.0
            r = profile(t, a, s, length)
            ring.append(bm.verts.new(P + n * math.cos(a) * r + b * math.sin(a) * r))
            meta.append((t, a, s))
        verts.append(ring)
    for i in range(stations):
        for j in range(sides):
            j1 = (j + 1) % sides
            bm.faces.new((verts[i][j], verts[i][j1], verts[i + 1][j1], verts[i + 1][j]))
    c0 = bm.verts.new(rings[0])
    c1 = bm.verts.new(rings[-1])
    meta.append((0.0, 0.0, 0.0))
    meta.append((1.0, 0.0, length))
    for j in range(sides):
        j1 = (j + 1) % sides
        bm.faces.new((c0, verts[0][j1], verts[0][j]))
        bm.faces.new((c1, verts[-1][j], verts[-1][j1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_from_bm(bm, name)
    me = obj.data
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="POINT")
    if color_fn is not None:
        for i, v in enumerate(me.vertices):
            t, a, s = meta[i] if i < len(meta) else (0.5, 0.0, 0.0)
            r, g, b = color_fn(t, a, s, length)
            attr.data[i].color = (r, g, b, 1.0)
    else:
        r, g, b = hex_rgb(hex_color or "#C9A094")
        col = (r, g, b, 1.0)
        for i in range(len(me.vertices)):
            attr.data[i].color = col
    me.color_attributes.active_color = attr
    print(f"[digestive] {name}: length={length:.1f} cm  tris={count_tris(obj)}")
    return obj


def stomach_profile(t, a, s, length):
    # Loft along the J *axis*, not the greater-curve tour — large radius would
    # self-intersect at the hook and read as a potato. Cap the radius.
    bulge = 2.45 * math.exp(-((t - 0.26) ** 2) / 0.055)
    body = 1.45 * math.exp(-((t - 0.50) ** 2) / 0.075)
    cardia = 0.80 + 0.55 * min(1.0, t / 0.14)
    pyl = 1.0 - 0.48 * max(0.0, (t - 0.80) / 0.20)
    r = (0.90 * cardia * pyl + bulge + body) * (1.0 + 0.32 * math.cos(a))
    return max(0.70, min(4.35, r))


def colon_profile(t, a, s, length):
    # Guide §1: cos(3a) tri-lobe + rhythmic haustra rings, period ~4 cm.
    base = 2.95
    cecum = 1.0 + 0.22 * math.exp(-(t * t) * 55.0)
    distal = 1.0 - 0.16 * max(0.0, min(1.0, (t - 0.86) / 0.14))
    tri = 1.0 + 0.16 * math.cos(3.0 * a)
    rings = 1.0 + 0.24 * (abs(math.sin(math.pi * s / 2.0)) ** 0.55)
    return base * cecum * distal * tri * rings


def small_profile(t, a, s, length):
    return 1.35 + 0.08 * math.sin(t * 90.0)


def eso_profile(t, a, s, length):
    return 1.00


def appendix_profile(t, a, s, length):
    return 0.40 * (1.0 - 0.25 * t)


def stomach_pts():
    # J *axis* (cardia → fundus → body → antrum → pylorus). The greater
    # curvature is the +radius, not extra path length.
    return [
        (1.0, -19.0, -3.0),
        (3.2, -16.6, -1.0),
        (5.4, -15.4, 0.4),
        (6.4, -17.6, 1.6),
        (6.0, -20.6, 2.8),
        (3.8, -23.2, 3.2),
        (0.6, -24.2, 2.6),
        (-3.0, -24.0, 2.0),
    ]


def esophagus_pts():
    return [
        (0.0, 5.0, -5.0),
        (0.0, 1.0, -6.0),
        (0.0, -6.0, -6.0),
        (0.0, -13.0, -5.2),
        (0.4, -16.5, -4.0),
        (1.0, -19.0, -3.0),
    ]


def colon_pts():
    # Frame: cecum → up the right → across (sagging, splenic higher) → down the left → sigmoid.
    return [
        (-11.0, -39.2, 2.0),
        (-11.6, -36.0, 1.0),
        (-12.0, -32.0, 0.2),
        (-12.0, -28.0, -0.4),
        (-11.0, -24.0, -1.0),          # hepatic flexure
        (-7.5, -25.5, 2.2),
        (-3.8, -28.2, 5.0),
        (0.0, -29.0, 6.0),             # transverse sag
        (4.2, -28.0, 4.8),
        (8.4, -25.0, 1.6),
        (12.0, -22.0, -2.0),           # splenic flexure (higher)
        (12.6, -26.0, -0.6),
        (12.5, -32.0, 0.1),
        (12.4, -36.5, 0.6),
        (12.0, -40.0, 1.0),
        (8.2, -42.2, 2.0),
        (4.2, -44.0, 0.4),
        (1.6, -45.2, -2.2),
        (0.0, -46.0, -4.0),            # rectum
    ]


def small_intestine_pts():
    """Packed oval coils inside the colon frame. 16 loops, deterministic."""
    pts = [
        (-3.0, -24.0, 2.0),   # pylorus / duodenal start
        (-6.0, -26.0, -2.0),
        (-5.0, -30.0, -3.0),
        (0.0, -29.2, -0.8),
        (3.2, -30.0, 1.2),
    ]
    # 4 x 4 oval coils in the central abdomen.
    n = 10
    idx = 0
    for iy in range(4):
        xs = range(4) if iy % 2 == 0 else range(3, -1, -1)
        for ix in xs:
            cx = -6.4 + ix * 4.25
            cy = -32.0 - iy * 2.55
            cz = 1.1 + ((ix + 2 * iy) % 3) * 2.55
            rx, ry = 3.15, 2.15
            # Enter each oval from the side facing the previous point.
            start = 0.0 if iy % 2 == 0 else math.pi
            if iy % 2 != 0:
                start = math.pi
            sign = 1.0 if (ix + iy) % 2 == 0 else -1.0
            for k in range(n):
                a = start + sign * 2.0 * math.pi * k / n
                pts.append((
                    cx + rx * math.cos(a),
                    cy + ry * math.sin(a),
                    cz + 0.40 * math.sin(2.0 * a + ix),
                ))
            idx += 1
    pts.append((-8.6, -37.6, 2.4))
    pts.append((-11.0, -38.0, 2.0))  # ileocecal valve
    return pts


def appendix_pts():
    return [
        (-11.0, -39.2, 2.0),
        (-10.6, -41.2, 2.1),
        (-10.1, -43.4, 1.4),
        (-9.4, -45.2, 1.0),
        (-9.0, -46.6, 0.6),
    ]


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


def join_and_budget(parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    root = parts[0]
    tris = count_tris(root)
    print(f"[digestive] joined tris={tris}")
    if tris > TRI_BUDGET:
        # Un-subdivide-style collapse. Haustra is a silhouette feature — keep ratio gentle.
        dec = root.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = TRI_BUDGET / max(1, tris)
        bpy.ops.object.modifier_apply(modifier=dec.name)
        print(f"[digestive] after decimate: {count_tris(root)} triangles")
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
    out = os.path.abspath(os.path.join(OUT_DIR, "digestive.glb"))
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
    print(f"[digestive] EXPORTED {out} ({os.path.getsize(out)} bytes, {count_tris(obj)} tris)")


def main():
    clear_scene()
    def greater(t):
        # Fundus: up-left dome. Body/antrum: left/inferior greater curve.
        up = max(0.0, 1.0 - t / 0.40)
        return Vector((0.55 + 0.45 * (1.0 - up), 0.75 * up - 0.35 * (1.0 - up), 0.18))

    eso = loft(esophagus_pts(), 22, 8, eso_profile, "Esophagus", hex_color=ESOPHAGUS)
    stom = loft(stomach_pts(), 48, 16, stomach_profile, "Stomach", preferred=greater, color_fn=stomach_color)
    col = loft(colon_pts(), 160, 12, colon_profile, "Colon", color_fn=colon_color)
    si = loft(small_intestine_pts(), 150, 8, small_profile, "SmallIntestine", hex_color=SMALL)
    app = loft(appendix_pts(), 12, 6, appendix_profile, "Appendix", hex_color=COLON)

    # Gold mesenteric threads over the coil pack — vessel-detail equivalent.
    mesentery = []
    strands = [
        [(-4.5, -31.5, 5.4), (0.0, -32.5, 6.2), (4.5, -31.8, 5.2)],
        [(-5.0, -34.8, 4.6), (0.2, -35.6, 5.5), (5.0, -34.6, 4.4)],
        [(-3.5, -37.5, 3.8), (0.0, -38.2, 4.6), (3.8, -37.4, 3.6)],
        [(-6.0, -33.0, 3.2), (-1.0, -34.0, 6.4), (5.5, -33.2, 3.0)],
    ]
    for i, pts in enumerate(strands):
        m = loft(pts, 10, 5, lambda t, a, s, L: 0.07, f"Mesen{i}", hex_color=MESENTERY)
        mesentery.append(m)

    root = join_and_budget([stom, col, si, eso, app] + mesentery)
    print_bbox(root, "digestive")
    export(root)


if __name__ == "__main__":
    main()
