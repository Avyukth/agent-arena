# lungs.py — paired lungs + bronchial tree for the three.js page.
#
# Run: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/lungs.py
# Look:  ... --python tools/blender/preview.py -- assets/organs/lungs.glb /tmp/lungs.png 6
#
# ANATOMY (ANATOMY-REFERENCE.md). Body frame: origin sternal notch,
# +x anatomical LEFT, +y superior, +z anterior. Units cm until the final *0.01.
#   each lung ~24 cm tall × 15 cm deep × ~11 cm wide — TALLER THAN THE LIVER
#   right: shorter and wider, 3 lobes (oblique + horizontal fissure)
#   left:  taller and narrower, 2 lobes + cardiac notch bitten out of the anterior border
#   trachea Ø 2 cm, bifurcates at the carina (0, -7, -4) into main bronchi
#   2–3 further generations, tapering ×0.7, buried-start branches
#
# Recognition features we must hit:
#   1. two asymmetric sacs — right shorter/wider, left with the cardiac-notch bite
#   2. 3 lobes right vs 2 lobes left, marked by fissure grooves
#   3. trachea splitting at the carina into a branching bronchial tree
#   4. concave diaphragm-shaped bases and above-clavicle apexes
#
# DETERMINISM: no randomness. Same script, same mesh.
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
TRI_BUDGET = 8000
CM = 0.01
# Anatomy Atelier palette — muted, desaturated, distinct zones.
LUNG_HEX = "#d4b0aa"         # pink-grey parenchyma
HILUM_HEX = "#6b4845"        # darker hilum — enough contrast to read as its own zone
TREE_HEX = "#e8dcc8"         # cream bronchial tree
PULM_HEX = "#9b93b8"         # lavender pulmonary arteries at the hilum


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.metaballs, bpy.data.objects,
                  bpy.data.curves, bpy.data.materials):
        for item in list(block):
            block.remove(item)


def ensure_object_mode():
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def new_mesh_object(name, bm):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def count_tris(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def report(obj, label):
    xs = [(obj.matrix_world @ v.co) for v in obj.data.vertices]
    lo = Vector((min(p.x for p in xs), min(p.y for p in xs), min(p.z for p in xs)))
    hi = Vector((max(p.x for p in xs), max(p.y for p in xs), max(p.z for p in xs)))
    print(f"[lungs] {label}: tris={count_tris(obj)}  "
          f"extent=({hi.x-lo.x:.3f},{hi.y-lo.y:.3f},{hi.z-lo.z:.3f})  "
          f"lo=({lo.x:.3f},{lo.y:.3f},{lo.z:.3f}) hi=({hi.x:.3f},{hi.y:.3f},{hi.z:.3f})")


def shade_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def recalc_normals(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def merge_by_distance(obj, dist):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def select_only(obj):
    ensure_object_mode()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def join_into(active, others):
    select_only(active)
    for o in others:
        if o is not None and o.name in bpy.data.objects:
            o.select_set(True)
    bpy.ops.object.join()
    return active


def hex_to_linear(h):
    h = h.lstrip("#")
    srgb = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return tuple(lin(c) for c in srgb)


def hex_to_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _set_input(bsdf, key, value):
    sock = bsdf.inputs.get(key)
    if sock is not None:
        sock.default_value = value


def make_mat(name, hex_color):
    """Matte-to-satin clay/wax: high roughness, faint sheen, no clearcoat."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    rgb = hex_to_linear(hex_color)
    srgb = hex_to_srgb(hex_color)
    mat.diffuse_color = (*srgb, 1.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_input(bsdf, "Base Color", (*rgb, 1.0))
        _set_input(bsdf, "Roughness", 0.80)
        _set_input(bsdf, "Metallic", 0.0)
        _set_input(bsdf, "Specular IOR Level", 0.14)
        _set_input(bsdf, "Specular", 0.14)
        _set_input(bsdf, "Sheen Weight", 0.18)
        _set_input(bsdf, "Sheen Roughness", 0.58)
        _set_input(bsdf, "Sheen Color", (0.90, 0.82, 0.80, 1.0))
        _set_input(bsdf, "Coat Weight", 0.0)
        _set_input(bsdf, "Clearcoat", 0.0)
        _set_input(bsdf, "Emission Color", (*rgb, 1.0))
        _set_input(bsdf, "Emission Strength", 0.025)
        _set_input(bsdf, "Emission", (*rgb, 1.0))
        _set_input(bsdf, "Subsurface Weight", 0.12)
        _set_input(bsdf, "Subsurface", 0.12)
    return mat


def force_base_color(mat, hex_color):
    rgb = hex_to_linear(hex_color)
    srgb = hex_to_srgb(hex_color)
    mat.diffuse_color = (*srgb, 1.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if not bsdf:
        return
    sock = bsdf.inputs.get("Base Color")
    if sock is None:
        return
    for link in list(mat.node_tree.links):
        if link.to_socket == sock:
            mat.node_tree.links.remove(link)
    sock.default_value = (rgb[0], rgb[1], rgb[2], 1.0)


def assign_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def paint_constant(obj, hex_color):
    mesh = obj.data
    attr = mesh.color_attributes.get("Color")
    if attr is None:
        attr = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    rgb = hex_to_linear(hex_color)
    for i in range(len(mesh.vertices)):
        attr.data[i].color = (*rgb, 1.0)


def paint_hilum(obj, centres, radius, base_hex, dark_hex):
    """Darken the medial root so the hilum reads as a different zone."""
    mesh = obj.data
    attr = mesh.color_attributes.get("Color")
    if attr is None:
        attr = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    base = Vector(hex_to_linear(base_hex))
    dark = Vector(hex_to_linear(dark_hex))
    r2 = radius * radius
    for i, v in enumerate(mesh.vertices):
        w = 0.0
        for c in centres:
            d2 = (v.co - c).length_squared
            w = max(w, math.exp(-d2 / r2))
        col = base.lerp(dark, min(1.0, w * 1.45))
        attr.data[i].color = (col.x, col.y, col.z, 1.0)


def decimate_to(obj, budget):
    tris = count_tris(obj)
    if tris <= budget:
        print(f"[lungs] {obj.name} under budget ({tris} <= {budget}), no decimate")
        return
    ratio = budget / max(1, tris)
    print(f"[lungs] decimate {obj.name} {tris} -> ~{budget}  ratio={ratio:.3f}")
    select_only(obj)
    mod = obj.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)
    print(f"[lungs] {obj.name} after decimate: {count_tris(obj)} triangles")


# metaballs were the first attempt; negative fissure balls cut the lungs into
# disconnected balloons. Lungs are now one deformed icosphere per side.


# ---------------------------------------------------------------------------
# circular loft (bronchial tree) — never curve bevel
# ---------------------------------------------------------------------------
def _cr1(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def catmull_resample(points, radii, n):
    pts = [Vector(p) for p in points]
    rs = [float(r) for r in radii]
    ext_p = [pts[0]] + pts + [pts[-1]]
    ext_r = [rs[0]] + rs + [rs[-1]]
    dense_p, dense_r = [], []
    steps = 10
    for i in range(1, len(ext_p) - 2):
        for j in range(steps):
            t = j / steps
            dense_p.append(_cr1(ext_p[i - 1], ext_p[i], ext_p[i + 1], ext_p[i + 2], t))
            dense_r.append(_cr1(ext_r[i - 1], ext_r[i], ext_r[i + 1], ext_r[i + 2], t))
    dense_p.append(pts[-1])
    dense_r.append(rs[-1])
    acc = [0.0]
    for i in range(len(dense_p) - 1):
        acc.append(acc[-1] + (dense_p[i + 1] - dense_p[i]).length)
    total = acc[-1] or 1.0
    out_p, out_r = [], []
    k = 0
    for i in range(n):
        s = total * i / (n - 1)
        while k < len(acc) - 2 and acc[k + 1] < s:
            k += 1
        span = acc[k + 1] - acc[k] or 1.0
        t = (s - acc[k]) / span
        out_p.append(dense_p[k].lerp(dense_p[k + 1], t))
        out_r.append(dense_r[k] * (1 - t) + dense_r[k + 1] * t)
    return out_p, out_r


def parallel_frames(tangents):
    t0 = tangents[0]
    n = Vector((0.0, 1.0, 0.0)) if abs(t0.y) < 0.85 else Vector((1.0, 0.0, 0.0))
    n = (n - t0 * n.dot(t0)).normalized()
    ns, bs = [], []
    prev = t0
    for t in tangents:
        axis = prev.cross(t)
        if axis.length > 1e-8:
            n = Matrix.Rotation(prev.angle(t), 3, axis.normalized()) @ n
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n).normalized()
        ns.append(n.copy())
        bs.append(b)
        prev = t
    return ns, bs


def loft_tube(name, points, radii, sides=7, n_stations=None, cap=True, ring_mod=0.0, ring_period=0.5):
    n_stations = n_stations or max(6, len(points) * 3)
    pts, rad = catmull_resample(points, radii, n_stations)
    if ring_mod:
        acc = 0.0
        for i, p in enumerate(pts):
            rad[i] *= 1.0 + ring_mod * math.cos(acc * 2.0 * math.pi / ring_period)
            if i + 1 < len(pts):
                acc += (pts[i + 1] - p).length
    tangents = []
    for i in range(len(pts)):
        if i == 0:
            tangents.append((pts[1] - pts[0]).normalized())
        elif i == len(pts) - 1:
            tangents.append((pts[-1] - pts[-2]).normalized())
        else:
            tangents.append((pts[i + 1] - pts[i - 1]).normalized())
    ns, bs = parallel_frames(tangents)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        ring = []
        r = max(0.04, rad[i])
        for j in range(sides):
            a = 2.0 * math.pi * j / sides
            loc = p + ns[i] * math.cos(a) * r + bs[i] * math.sin(a) * r
            ring.append(bm.verts.new(loc))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(sides):
            j1 = (j + 1) % sides
            try:
                bm.faces.new((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]))
            except ValueError:
                pass
    if cap:
        c0 = bm.verts.new(pts[0])
        c1 = bm.verts.new(pts[-1])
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_mesh_object(name, bm)


# ---------------------------------------------------------------------------
# lung sacs — local frame: +X lateral (away from midline), +Y up, +Z anterior
# One connected half-cone per lung, then gaussian creases for the fissures.
# ---------------------------------------------------------------------------
def build_lung_mesh(side):
    """side = +1 left, -1 right. Returns a mesh in local centimetres."""
    bm = bmesh.new()
    # Blender 5 bmesh: subdivisions=5 → 5120 faces (API is one step coarser than the UI).
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=5, diameter=2.0)

    # Half-extents. Right shorter+wider; left taller+narrower. ~24 cm tall.
    if side < 0:
        sx, sy, sz = 6.3, 10.5, 7.5
    else:
        sx, sy, sz = 5.0, 12.25, 7.5

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z  # unit sphere
        apex_t = max(0.0, y)              # 0 equator → 1 +Y pole
        base_t = max(0.0, -y)

        # Tall half-cone: taper to a rounded apex, slightly fuller base.
        taper = 1.0 - 0.42 * apex_t * apex_t
        x *= sx * taper
        y *= sy
        z *= sz * taper * (1.0 + 0.10 * base_t)

        # Medial face (x<0): flatten and cup around the heart.
        if x < 0.0:
            x *= 0.38 + 0.20 * max(0.0, 1.0 + x / (sx * taper or 1))
            hollow = math.exp(-((y / sy) + 0.10) ** 2 / 0.50) * math.exp(-((z / sz) - 0.20) ** 2 / 0.70)
            cup = 2.2 if side > 0 else 1.0
            x -= cup * hollow

        # Cardiac notch: a real bite on the left lung's anterior-medial-lower border.
        if side > 0:
            notch = Vector((-1.7, -3.8, 6.1))
            d2 = (Vector((x, y, z)) - notch).length_squared
            w = math.exp(-d2 / (3.8 * 3.8))
            x -= 2.6 * w
            z -= 2.8 * w
            y += 0.25 * w

        # Concave diaphragm base: lift the centre of the bottom face.
        if y < -0.15 * sy:
            radial = math.sqrt((x / sx) ** 2 + (z / sz) ** 2)
            y += (1.0 - min(1.0, radial)) * 2.0 * ((-y / sy) ** 1.15)

        # Sharper anterior border, rounder posterior.
        if z > 0.15 * sz:
            x *= 1.0 - 0.10 * (z / sz)

        # Hilum dent, medial mid-face.
        hilum = Vector((-sx * 0.55, -0.8, -0.6))
        hw = math.exp(-(Vector((x, y, z)) - hilum).length_squared / (2.4 * 2.4))
        x += 1.1 * hw

        # Oblique fissure: high-posterior → low-anterior. Deep groove, not a cut.
        # axis ≈ 0 along that plane.
        axis = (y / sy) + 0.62 * (z / sz)
        w_ob = math.exp(-(axis * axis) / 0.016)
        inward = 0.22 * w_ob
        x *= 1.0 - inward
        z *= 1.0 - inward * 0.85
        y *= 1.0 - inward * 0.25

        # Horizontal fissure on the RIGHT only, front half → 3 lobes.
        if side < 0 and z > 0.3:
            w_hz = math.exp(-((y / sy) - 0.05) ** 2 / 0.008)
            pinch = 0.16 * w_hz
            x *= 1.0 - pinch
            z *= 1.0 - pinch
            # Middle-lobe shelf: bulge the remaining anterior wedge forward.
            ml = math.exp(-((y / sy) + 0.14) ** 2 / 0.12) * max(0.0, z / sz)
            z += 0.85 * ml
            x += 0.22 * ml

        v.co = Vector((x, y, z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    name = "LeftLungRaw" if side > 0 else "RightLungRaw"
    obj = new_mesh_object(name, bm)
    print(f"[lungs] sculpted {name}: {count_tris(obj)} tris")
    return obj


def scale_and_place_lung(obj, side):
    """Hit the reference dimensions, then put the lung in the body frame."""
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    lo = Vector((min(xs), min(ys), min(zs)))
    hi = Vector((max(xs), max(ys), max(zs)))
    size = hi - lo
    # Right: shorter+wider  21 x 12.5 x 15.  Left: taller+narrower 24.5 x 10 x 15.
    if side < 0:
        target = Vector((12.5, 21.0, 15.0))
        centre_body = Vector((-8.5, -8.0, -1.0))
    else:
        target = Vector((10.0, 24.5, 15.0))
        centre_body = Vector((8.5, -8.5, -1.0))
    sx = target.x / (size.x or 1)
    sy = target.y / (size.y or 1)
    sz = target.z / (size.z or 1)
    local_c = (lo + hi) * 0.5
    for v in obj.data.vertices:
        q = v.co - local_c
        # local +X is lateral; on the right lung (side<0, body -X) we must flip X
        # so the medial face (currently -X local) faces the midline.
        v.co.x = q.x * sx * side          # left: +lateral = +X body; right: +lateral = -X body
        v.co.y = q.y * sy
        v.co.z = q.z * sz
        v.co += centre_body
    obj.data.update()
    obj.name = "LeftLung" if side > 0 else "RightLung"
    recalc_normals(obj)
    return obj


# ---------------------------------------------------------------------------
# bronchial tree in body-frame centimetres
# ---------------------------------------------------------------------------
def build_tree():
    parts = []
    # Trachea: larynx neighbourhood down to carina. Slight back-drift to z=-4.
    # Cartilage rings every ~0.5 cm via radius modulation.
    parts.append(loft_tube(
        "Trachea",
        [(0.0, 5.6, -0.8), (0.0, 1.5, -2.4), (0.0, -3.0, -3.6), (0.0, -7.0, -4.0)],
        [1.10, 1.02, 1.00, 1.05],
        sides=8, n_stations=24, ring_mod=0.08, ring_period=0.5,
    ))
    # Main bronchi. Right: steeper, wider, shorter. Left: longer, more horizontal.
    # Child starts BURIED in the carina.
    parts.append(loft_tube(
        "RightMain",
        [(0.15, -6.7, -3.95), (-2.2, -7.8, -3.5), (-5.0, -9.0, -3.0)],
        [0.90, 0.82, 0.72], sides=7, n_stations=12,
    ))
    parts.append(loft_tube(
        "LeftMain",
        [(-0.15, -6.7, -3.95), (2.4, -8.0, -3.5), (5.0, -9.2, -3.0)],
        [0.75, 0.68, 0.60], sides=7, n_stations=14,
    ))

    # Right lobar (3): upper, middle, lower from the right hilum.
    rh = Vector((-5.0, -9.0, -3.0))
    parts.append(loft_tube("RUpper", [rh + Vector((0.3, 0.3, 0.2)), rh + Vector((-1.2, 2.6, -0.6)), rh + Vector((-2.4, 4.8, -1.4))],
                           [0.55, 0.42, 0.32], sides=6, n_stations=8))
    parts.append(loft_tube("RMiddle", [rh + Vector((0.2, 0.1, 0.3)), rh + Vector((-1.0, 0.2, 2.0)), rh + Vector((-1.8, -0.2, 3.6))],
                            [0.48, 0.38, 0.28], sides=6, n_stations=8))
    parts.append(loft_tube("RLower", [rh + Vector((0.2, -0.2, 0.1)), rh + Vector((-1.1, -2.4, -0.8)), rh + Vector((-1.8, -4.8, -1.2))],
                           [0.58, 0.44, 0.32], sides=6, n_stations=8))

    # Left lobar (2): upper (with a lingular child) and lower.
    lh = Vector((5.0, -9.2, -3.0))
    parts.append(loft_tube("LUpper", [lh + Vector((-0.3, 0.3, 0.2)), lh + Vector((1.1, 2.8, -0.4)), lh + Vector((2.0, 5.2, -1.2))],
                           [0.50, 0.40, 0.30], sides=6, n_stations=8))
    parts.append(loft_tube("LLower", [lh + Vector((-0.2, -0.2, 0.1)), lh + Vector((1.0, -2.6, -0.8)), lh + Vector((1.6, -5.2, -1.1))],
                           [0.52, 0.40, 0.30], sides=6, n_stations=8))
    # Lingular branch off the left upper (anterior-inferior).
    parts.append(loft_tube("Lingular", [lh + Vector((0.4, 1.2, 0.4)), lh + Vector((1.0, -0.4, 2.2)), lh + Vector((1.4, -1.8, 3.4))],
                            [0.36, 0.28, 0.22], sides=5, n_stations=7))

    # Segmental generation: two children per lobar, deterministic spread, taper ×0.7.
    def kids(origin, direction, radius, length, tag):
        o = Vector(origin)
        d = Vector(direction).normalized()
        axis = d.cross(Vector((0, 1, 0)))
        if axis.length < 0.15:
            axis = d.cross(Vector((1, 0, 0)))
        axis.normalize()
        binorm = d.cross(axis).normalized()
        out = []
        for i, s in enumerate((-1.0, 1.0)):
            cd = (d * 0.82 + axis * (0.50 * s) + binorm * (0.18 * (1 if i == 0 else -1)) + Vector((0, -0.28, 0))).normalized()
            start = o + d * (-radius * 0.4)
            end = start + cd * length
            mid = start.lerp(end, 0.5) + binorm * (0.15 * length * s)
            out.append(loft_tube(f"{tag}{i}", [start, mid, end],
                                 [radius, radius * 0.82, radius * 0.70],
                                 sides=5, n_stations=6))
        return out

    parts += kids(rh + Vector((-2.4, 4.8, -1.4)), Vector((-0.4, 0.8, -0.3)), 0.28, 2.4, "RU")
    parts += kids(rh + Vector((-1.8, -0.2, 3.6)), Vector((-0.3, -0.1, 0.8)), 0.24, 2.0, "RM")
    parts += kids(rh + Vector((-1.8, -4.8, -1.2)), Vector((-0.25, -0.85, -0.2)), 0.28, 2.4, "RL")
    parts += kids(lh + Vector((2.0, 5.2, -1.2)), Vector((0.35, 0.85, -0.25)), 0.26, 2.4, "LU")
    parts += kids(lh + Vector((1.6, -5.2, -1.1)), Vector((0.22, -0.88, -0.15)), 0.26, 2.4, "LL")

    tree = join_into(parts[0], parts[1:])
    tree.name = "BronchialTree"
    merge_by_distance(tree, 0.04)
    shade_smooth(tree)
    recalc_normals(tree)
    return tree


def build_pulmonary_vessels():
    """Lavender pulmonary arteries entering each hilum — a colour zone distinct
    from the cream bronchi and the pink parenchyma."""
    parts = []
    rh = Vector((-5.0, -9.0, -3.0))
    lh = Vector((5.0, -9.2, -3.0))
    # Trunk stubs arriving at each hilum, then 2–3 intrapulmonary twigs.
    parts.append(loft_tube("RPA_hilum",
        [(-1.6, -8.2, -3.4), (-3.4, -8.7, -3.2), rh],
        [0.70, 0.62, 0.55], sides=6, n_stations=8))
    parts.append(loft_tube("RPA_up",
        [rh + Vector((0.2, 0.1, 0.1)), rh + Vector((-1.0, 2.2, -0.5)), rh + Vector((-1.8, 4.0, -1.1))],
        [0.38, 0.30, 0.22], sides=5, n_stations=7))
    parts.append(loft_tube("RPA_dn",
        [rh + Vector((0.2, -0.1, 0.1)), rh + Vector((-0.9, -2.2, -0.6)), rh + Vector((-1.5, -4.2, -0.9))],
        [0.38, 0.30, 0.22], sides=5, n_stations=7))
    parts.append(loft_tube("LPA_hilum",
        [(1.6, -8.3, -3.4), (3.4, -8.8, -3.2), lh],
        [0.62, 0.55, 0.48], sides=6, n_stations=8))
    parts.append(loft_tube("LPA_up",
        [lh + Vector((-0.2, 0.1, 0.1)), lh + Vector((0.9, 2.4, -0.4)), lh + Vector((1.6, 4.4, -1.0))],
        [0.34, 0.26, 0.20], sides=5, n_stations=7))
    parts.append(loft_tube("LPA_dn",
        [lh + Vector((-0.2, -0.1, 0.1)), lh + Vector((0.8, -2.4, -0.6)), lh + Vector((1.3, -4.4, -0.9))],
        [0.34, 0.26, 0.20], sides=5, n_stations=7))
    pulm = join_into(parts[0], parts[1:])
    pulm.name = "PulmonaryArteries"
    shade_smooth(pulm)
    recalc_normals(pulm)
    return pulm


def apply_cm(*objs):
    for obj in objs:
        for v in obj.data.vertices:
            v.co *= CM
        obj.data.update()
        recalc_normals(obj)


def export(objs):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(os.path.join(OUT_DIR, "lungs.glb"))
    ensure_object_mode()
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    kwargs = dict(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=False,
        export_materials="EXPORT",
        export_yup=True,
        export_vertex_color="ACTIVE",
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        for k in list(kwargs):
            if "draco" in k or "vertex_color" in k:
                kwargs.pop(k)
        bpy.ops.export_scene.gltf(**kwargs)
    n = sum(count_tris(o) for o in objs)
    print(f"[lungs] EXPORTED {out} ({os.path.getsize(out)} bytes, {n} triangles total)")
    return out


def main():
    clear_scene()
    right = build_lung_mesh(-1)
    scale_and_place_lung(right, -1)
    report(right, "right lung body-cm")

    left = build_lung_mesh(+1)
    scale_and_place_lung(left, +1)
    report(left, "left lung body-cm")

    lungs = join_into(right, [left])
    lungs.name = "Lungs"
    shade_smooth(lungs)
    recalc_normals(lungs)
    report(lungs, "both lungs")

    tree = build_tree()
    report(tree, "bronchial tree")
    pulm = build_pulmonary_vessels()
    report(pulm, "pulmonary arteries")

    extras = count_tris(tree) + count_tris(pulm)
    total = count_tris(lungs) + extras
    print(f"[lungs] pre-budget total {total}")
    if total > TRI_BUDGET:
        lung_budget = max(2800, TRI_BUDGET - extras)
        decimate_to(lungs, lung_budget)

    mat_lung = make_mat("Parenchyma", LUNG_HEX)
    mat_tree = make_mat("Bronchus", TREE_HEX)
    mat_pulm = make_mat("PulmonaryArtery", PULM_HEX)
    assign_material(lungs, mat_lung)
    assign_material(tree, mat_tree)
    assign_material(pulm, mat_pulm)
    paint_hilum(
        lungs,
        [Vector((-5.0, -9.0, -3.0)), Vector((5.0, -9.2, -3.0))],
        radius=4.6,
        base_hex=LUNG_HEX,
        dark_hex=HILUM_HEX,
    )
    paint_constant(tree, TREE_HEX)
    paint_constant(pulm, PULM_HEX)

    force_base_color(mat_lung, LUNG_HEX)
    force_base_color(mat_tree, TREE_HEX)
    force_base_color(mat_pulm, PULM_HEX)
    apply_cm(lungs, tree, pulm)
    report(lungs, "lungs scene units")
    report(tree, "tree scene units")
    report(pulm, "pulm scene units")
    export([lungs, tree, pulm])


if __name__ == "__main__":
    main()
