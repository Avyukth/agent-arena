# heart.py — anatomically-shaped heart for the three.js page.
#
# Run: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/heart.py
# Look:  ... --python tools/blender/preview.py -- assets/organs/heart.glb /tmp/heart.png 6
#
# WHY THIS REWRITE (two prior iterations failed the naming test):
#   v1 voxel-remeshed the whole organ at 0.16 and swallowed the great vessels.
#   v2 remeshed fine then decimated 122k→9k, wrecking the surface; curve bevel
#      produced 4-sided ribbons (~92/56/44 faces) instead of round tubes.
# This version:
#   - lathes a blunt cone for the ventricles so the apex is a real taper, not a ball
#   - keeps atria as separate lobes sitting above a coronary-sulcus waist
#   - lofts great vessels as parallel-transport circular tubes (never curve bevel)
#   - remeshes the BODY only, at near-budget density; vessels are joined after
#   - budgets in TRIANGLES (loop_triangles), not faces
#
# ANATOMY (ANATOMY-REFERENCE.md), body frame: origin sternal notch,
# +x anatomical LEFT, +y superior, +z anterior. Units cm until the final *0.01.
#   blunt cone 12 x 8.5 x 6 cm, ~300 g
#   apex at (+9, -16, +4), long axis down-forward-left ~45°
#   LV forms the apex and left border; RV is the anterior face
#   aortic arch candy-canes with 3 branches; pulmonary trunk crosses IN FRONT
#   SVC enters the right atrium from above
#
# DETERMINISM: no randomness. Same script, same mesh.
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
TRI_BUDGET = 9000
CM = 0.01
MYO_HEX = "#8E3B34"


# ---------------------------------------------------------------------------
# scene / mesh utilities
# ---------------------------------------------------------------------------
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
    print(f"[heart] {label}: tris={count_tris(obj)}  "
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


def _strip_bool_mods(obj):
    for mod in list(obj.modifiers):
        obj.modifiers.remove(mod)


def close_holes(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    boundary = [e for e in bm.edges if e.is_boundary]
    if boundary:
        try:
            bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
        except Exception:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def boolean_union(a, b):
    """Fuse b into a. Verify the modifier actually applied before deleting b."""
    close_holes(a)
    close_holes(b)
    select_only(a)
    n0 = len(a.data.vertices)
    for solver in ("EXACT", "FLOAT", "MANIFOLD"):
        _strip_bool_mods(a)
        mod = a.modifiers.new("Bool", "BOOLEAN")
        mod.operation = "UNION"
        try:
            mod.solver = solver
        except TypeError:
            pass
        mod.object = b
        n_before_mods = len(a.modifiers)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        still = any(m.name == "Bool" for m in a.modifiers)
        grew = len(a.data.vertices) > n0 + 4
        if (not still) and grew:
            print(f"[heart] union {b.name} via {solver}  verts {n0}->{len(a.data.vertices)}")
            bpy.data.objects.remove(b, do_unlink=True)
            return a
        print(f"[heart] union {b.name} {solver} no-op (still={still} grew={grew} mods={n_before_mods})")
        _strip_bool_mods(a)
    print(f"[heart] union {b.name} fell back to join")
    return join_into(a, [b])


def decimate_to(obj, budget):
    tris = count_tris(obj)
    if tris <= budget:
        print(f"[heart] under budget ({tris} <= {budget}), no decimate")
        return
    ratio = budget / max(1, tris)
    print(f"[heart] decimate {tris} -> ~{budget}  ratio={ratio:.3f}")
    select_only(obj)
    mod = obj.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)
    print(f"[heart] after decimate: {count_tris(obj)} triangles")


def hex_to_linear(h):
    h = h.lstrip("#")
    srgb = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return tuple(lin(c) for c in srgb)


def assign_material(obj, name, hex_color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    rgb = hex_to_linear(hex_color)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    mat.diffuse_color = (*rgb, 1.0)
    obj.data.materials.clear()
    obj.data.materials.append(mat)


# ---------------------------------------------------------------------------
# lathe (ventricle cone) and spheres (atria / auricles)
# ---------------------------------------------------------------------------
def lathe_y(name, profile, segments):
    """Revolve (radius, y) pairs about +Y. profile[0] is the apex."""
    bm = bmesh.new()
    rings = []
    for radius, y in profile:
        if radius < 0.04:
            rings.append([bm.verts.new((0.0, y, 0.0))])
        else:
            ring = []
            for j in range(segments):
                a = 2.0 * math.pi * j / segments
                ring.append(bm.verts.new((radius * math.cos(a), y, radius * math.sin(a))))
            rings.append(ring)

    def fan(pole, ring, flip):
        n = len(ring)
        for j in range(n):
            vs = [pole[0], ring[j], ring[(j + 1) % n]]
            if flip:
                vs = [vs[0], vs[2], vs[1]]
            try:
                bm.faces.new(vs)
            except ValueError:
                pass

    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            fan(a, b, flip=False)
            continue
        if len(b) == 1:
            fan(b, a, flip=True)
            continue
        n = segments
        for j in range(n):
            j1 = (j + 1) % n
            try:
                bm.faces.new((a[j], a[j1], b[j1], b[j]))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    return new_mesh_object(name, bm)


def ellipsoid(name, loc, radii, u=18, v=12):
    bm = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    except TypeError:
        bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, diameter=2.0)
    c = Vector(loc)
    rx, ry, rz = radii
    for vert in bm.verts:
        vert.co.x = vert.co.x * rx + c.x
        vert.co.y = vert.co.y * ry + c.y
        vert.co.z = vert.co.z * rz + c.z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_mesh_object(name, bm)


# ---------------------------------------------------------------------------
# circular loft — the only vessel builder. Curve bevel is banned here.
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
    steps = 12
    for i in range(1, len(ext_p) - 2):
        for j in range(steps):
            t = j / steps
            dense_p.append(_cr1(ext_p[i - 1], ext_p[i], ext_p[i + 1], ext_p[i + 2], t))
            dense_r.append(_cr1(ext_r[i - 1], ext_r[i], ext_r[i + 1], ext_r[i + 2], t))
    dense_p.append(pts[-1])
    dense_r.append(rs[-1])
    # re-sample by arc length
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


def loft_tube(name, points, radii, sides=8, n_stations=None, cap=True):
    n_stations = n_stations or max(8, len(points) * 3)
    pts, rad = catmull_resample(points, radii, n_stations)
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
        r = max(0.05, rad[i])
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
    obj = new_mesh_object(name, bm)
    print(f"[heart] tube {name}: {count_tris(obj)} tris  sides={sides} stations={n_stations}")
    return obj


# ---------------------------------------------------------------------------
# body construction
# ---------------------------------------------------------------------------
def build_ventricle():
    """Blunt cone, 12 cm long. Apex is a real taper. Waist at the coronary sulcus."""
    # (radius, y)  apex at y=-7.2, ventricular roof at y=+2.4  → ~9.6 cm of ventricle;
    # atria sit above and bring base-to-apex to ~12 cm.
    profile = [
        (0.00, -7.20),   # closed pole
        (0.30, -6.85),   # gradual taper — blunt cone, no nipple
        (0.70, -6.15),
        (1.20, -5.20),
        (1.75, -4.10),
        (2.25, -2.90),
        (2.70, -1.60),
        (3.05, -0.35),
        (3.30,  0.75),   # widest ventricular mass
        (3.18,  1.40),
        (2.50,  1.95),   # coronary-sulcus waist
        (1.80,  2.28),
        (0.85,  2.42),
        (0.00,  2.52),   # closed roof
    ]
    obj = lathe_y("Ventricle", profile, segments=48)
    close_holes(obj)
    # LV (anatomical left = +X) is the bulk and forms the apex and left border.
    # RV is thinner and wraps the FRONT (+Z). Apex is pulled left and a little forward.
    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        t_apex = max(0.0, min(1.0, (-y - 0.5) / 6.7))   # 0 at mid, 1 at apex
        t_vent = max(0.0, min(1.0, (2.4 - y) / 9.6))
        # shift the whole cone left as it tapers, so LV owns the apex
        x += 1.55 * t_apex
        # fatten the left (+X) wall, slim the right
        if x > 0.2:
            x = 0.2 + (x - 0.2) * 1.28
        else:
            x *= 0.82
        # RV anterior wrap on the right-front of the ventricles
        if y < 1.8:
            rv = max(0.0, -x + 0.4) / 3.4
            z += 1.45 * rv * t_vent
            z += 0.28 * t_vent
        # flatten overall depth toward 6 cm
        z *= 0.80
        v.co.x, v.co.y, v.co.z = x, y, z
    obj.data.update()
    return obj


def build_atria():
    # Two rounded bumps sitting on the ventricular base, slightly posterior,
    # each with a dog-ear auricle wrapping forward. Gap at y≈2.5 is the sulcus.
    la = ellipsoid("LA", (1.70, 3.35, -1.25), (1.90, 1.35, 1.45), u=20, v=12)
    ra = ellipsoid("RA", (-2.20, 3.20, 0.10), (1.55, 1.70, 1.40), u=20, v=12)
    lau = ellipsoid("LAuricle", (2.60, 2.50, 1.20), (0.95, 0.55, 1.20), u=14, v=10)
    rau = ellipsoid("RAuricle", (-1.50, 2.40, 1.80), (0.82, 0.50, 1.10), u=14, v=10)
    return [la, ra, lau, rau]


def groove_segment(obj, p0, p1, width, depth):
    """Gaussian crease along a segment: pull surface vertices inward (toward local Y axis)."""
    a, b = Vector(p0), Vector(p1)
    ab = b - a
    lab2 = ab.length_squared or 1.0
    for v in obj.data.vertices:
        p = v.co
        t = max(0.0, min(1.0, (p - a).dot(ab) / lab2))
        closest = a + ab * t
        d = (p - closest).length
        w = math.exp(-(d * d) / (width * width))
        if w < 0.03:
            continue
        axis = Vector((1.1, p.y, 0.15))
        inward = axis - p
        if inward.length < 1e-5:
            continue
        inward.normalize()
        v.co = p + inward * (depth * w)
    obj.data.update()


def groove_ring(obj, center, normal, ring_r, width, depth):
    """Coronary sulcus: a ring crease around the base of the ventricles."""
    c = Vector(center)
    n = Vector(normal).normalized()
    for v in obj.data.vertices:
        rel = v.co - c
        dist_plane = rel.dot(n)
        radial = rel - n * dist_plane
        r = radial.length
        d = math.sqrt((r - ring_r) ** 2 + dist_plane ** 2)
        w = math.exp(-(d * d) / (width * width))
        if w < 0.03:
            continue
        inward = -radial.normalized() if r > 1e-5 else Vector((0, 0, 0))
        v.co = v.co + (inward * 0.7 + n * (-0.3 if dist_plane > 0 else 0.15)) * (depth * w)
    obj.data.update()


def build_body():
    vent = build_ventricle()
    atria = build_atria()
    body = vent
    body.name = "Heart"
    for a in atria:
        body = boolean_union(body, a)
    report(body, "body unioned")
    # Do NOT voxel-remesh: it rounds the apex and we would then have to
    # decimate the vessels with the body. A light weld is enough.
    merge_by_distance(body, 0.03)
    # anterior interventricular sulcus, base → apex, slightly left of midline
    groove_segment(body, (0.50, 1.5, 2.65), (1.50, -5.8, 0.85), width=0.95, depth=0.85)
    # coronary sulcus ring between atria and ventricles
    groove_ring(body, (0.35, 2.20, 0.05), (0.05, 1.0, 0.10), ring_r=2.45, width=0.60, depth=0.58)
    recalc_normals(body)
    shade_smooth(body)
    report(body, "body grooved")
    # Spend the budget on the body BEFORE vessels join, so tubes stay round.
    decimate_to(body, 7200)
    shade_smooth(body)
    return body


def build_vessels():
    """Great vessels: the strongest 'this is a heart' cue. Round tubes, joined later."""
    vessels = []
    # Aorta: rises, candy-canes right-to-left and front-to-back, then descends behind.
    aorta_pts = [
        (0.20, 2.15, 0.20),
        (0.15, 3.70, 0.45),
        (0.25, 5.15, 0.15),
        (0.90, 6.15, -0.55),
        (2.20, 5.70, -1.55),
        (2.45, 4.15, -2.30),
        (2.25, 1.80, -2.55),
        (2.05, -0.80, -2.62),
        (1.95, -3.60, -2.68),
    ]
    aorta_r = [1.30, 1.28, 1.22, 1.18, 1.12, 1.08, 1.02, 0.98, 0.95]
    vessels.append(loft_tube("Aorta", aorta_pts, aorta_r, sides=8, n_stations=28))

    # Three branches off the top of the arch: brachiocephalic, LCC, LSA.
    vessels.append(loft_tube(
        "Brachiocephalic",
        [(0.35, 6.05, -0.25), (-0.35, 7.20, -0.05), (-1.25, 8.85, 0.25)],
        [0.62, 0.58, 0.52], sides=6, n_stations=10,
    ))
    vessels.append(loft_tube(
        "LCC",
        [(0.95, 6.20, -0.55), (1.00, 7.55, -0.60), (1.05, 9.05, -0.55)],
        [0.48, 0.44, 0.40], sides=6, n_stations=10,
    ))
    vessels.append(loft_tube(
        "LSA",
        [(1.70, 5.95, -1.05), (2.25, 7.20, -1.10), (2.85, 8.50, -1.05)],
        [0.48, 0.44, 0.40], sides=6, n_stations=10,
    ))

    # Pulmonary trunk: leaves the RV and crosses IN FRONT of the aortic root, then T-splits.
    vessels.append(loft_tube(
        "PulmonaryTrunk",
        [(0.70, 1.70, 1.55), (0.50, 3.25, 1.90), (0.20, 4.55, 1.55), (0.05, 5.20, 1.05)],
        [1.22, 1.16, 1.08, 0.98], sides=8, n_stations=16,
    ))
    vessels.append(loft_tube(
        "LPA",
        [(0.05, 5.20, 1.05), (1.45, 4.95, 0.55), (2.90, 4.55, 0.20)],
        [0.85, 0.78, 0.70], sides=6, n_stations=10,
    ))
    vessels.append(loft_tube(
        "RPA",
        [(0.05, 5.20, 1.05), (-1.35, 4.90, 0.50), (-2.75, 4.50, 0.15)],
        [0.85, 0.78, 0.70], sides=6, n_stations=10,
    ))

    # SVC: vertical tube into the right atrium from above.
    vessels.append(loft_tube(
        "SVC",
        [(-2.05, 7.10, 0.05), (-2.10, 5.20, 0.08), (-2.15, 3.40, 0.18)],
        [1.00, 1.00, 1.05], sides=8, n_stations=10,
    ))

    # Anterior interventricular (LAD) coronary — stays ON the groove, stops short of the apex.
    vessels.append(loft_tube(
        "LAD",
        [(0.50, 1.55, 2.50), (0.80, 0.05, 2.45), (1.15, -2.00, 2.00),
         (1.40, -3.80, 1.40), (1.55, -5.40, 0.85)],
        [0.26, 0.24, 0.22, 0.20, 0.18], sides=6, n_stations=14,
    ))
    return vessels


# ---------------------------------------------------------------------------
# anatomical placement (body frame, then * CM)
# ---------------------------------------------------------------------------
def place_anatomically(obj):
    """Scale cm → scene units and put the apex at (+9, -16, +4) cm with the
    long axis pointing down-forward-left. Spin so the RV faces the viewer."""
    # Local apex = lowest-Y vertex, biased to the left (LV).
    verts = [v.co.copy() for v in obj.data.vertices]
    y_lo = min(p.y for p in verts)
    band = [p for p in verts if p.y < y_lo + 0.6]
    apex_local = max(band, key=lambda p: p.x) if band else min(verts, key=lambda p: p.y)

    # Rotations from the reference: spin about long axis so RV (+Z) is anterior,
    # then lean left ~40° about Z, then tip the apex forward ~25° about X.
    rot = (
        Matrix.Rotation(math.radians(-24.0), 4, "X")
        @ Matrix.Rotation(math.radians(42.0), 4, "Z")
        @ Matrix.Rotation(math.radians(-30.0), 4, "Y")
    )
    scale = Matrix.Scale(CM, 4)
    world_apex = Vector((9.0, -16.0, 4.0)) * CM
    apex_h = Vector((apex_local.x, apex_local.y, apex_local.z, 1.0))
    transformed = (rot @ scale @ apex_h).to_3d()
    trans = Matrix.Translation(world_apex - transformed)
    obj.matrix_world = trans @ rot @ scale
    select_only(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    recalc_normals(obj)
    return obj


def export(obj):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(os.path.join(OUT_DIR, "heart.glb"))
    select_only(obj)
    kwargs = dict(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=False,
        export_materials="EXPORT",
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        kwargs.pop("export_draco_mesh_compression_enable", None)
        kwargs.pop("export_draco_mesh_compression_level", None)
        kwargs.pop("export_draco_position_quantization", None)
        kwargs.pop("export_draco_normal_quantization", None)
        bpy.ops.export_scene.gltf(**kwargs)
    print(f"[heart] EXPORTED {out} ({os.path.getsize(out)} bytes, {count_tris(obj)} triangles)")
    return out


def main():
    clear_scene()
    body = build_body()
    vessels = build_vessels()
    heart = join_into(body, vessels)
    heart.name = "Heart"
    # Do not merge-by-distance here: thin coronaries would collapse.
    # Do not decimate here: that is what turned round tubes into ribbons.
    shade_smooth(heart)
    recalc_normals(heart)
    report(heart, "joined body+vessels")
    tris = count_tris(heart)
    if tris > TRI_BUDGET * 1.12:
        print(f"[heart] WARNING over budget after vessels ({tris}); leaving tubes intact")
    shade_smooth(heart)
    heart = place_anatomically(heart)
    assign_material(heart, "Myocardium", MYO_HEX)
    report(heart, "placed (scene units)")
    # extents in cm for the log
    xs = [v.co for v in heart.data.vertices]
    lo = Vector((min(p.x for p in xs), min(p.y for p in xs), min(p.z for p in xs)))
    hi = Vector((max(p.x for p in xs), max(p.y for p in xs), max(p.z for p in xs)))
    print(f"[heart] cm extent=({(hi.x-lo.x)/CM:.2f}, {(hi.y-lo.y)/CM:.2f}, {(hi.z-lo.z)/CM:.2f})")
    print(f"[heart] cm centre=({((lo.x+hi.x)/2)/CM:.2f}, {((lo.y+hi.y)/2)/CM:.2f}, {((lo.z+hi.z)/2)/CM:.2f})")
    export(heart)


if __name__ == "__main__":
    main()
