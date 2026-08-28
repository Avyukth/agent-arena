# brain.py — anatomical brain (two hemispheres, gyri/sulci, cerebellum, brainstem)
# plus a paired seahorse hippocampus exported as its own glb.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/brain.py
#
# ANATOMY (ANATOMY-REFERENCE.md, cm, origin = sternal notch, +x left, +y up, +z anterior):
#   cerebrum 16.5 AP × 14 wide × 9.5 tall, centre (0, +22, −1), pitch −10°
#   cerebellum 10 × 5 × 5 at (0, +17.5, −6)
#   brainstem taper (0, +18, −4) → (0, +13, −5)
#   hippocampus: paired, medial temporal lobe, seahorse curve
#
# DETERMINISM: seeded value-noise only. No random.
import bmesh
import bpy
import math
import os
import sys
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neuro_lib import (
    add_loft, apply_body_transform, bm_with_color, catmull_points, count_tris,
    decimate_to, export_glb, hex_rgb, join_objects, lerp_rgb, make_noise3d,
    mesh_from_bm, resample_arc, ridged_fbm, render_look, clear_scene, CM,
)

TRI_BUDGET = 12000
GYRUS = hex_rgb(0xC9938B)
SULCUS = hex_rgb(0x4A2420)  # dark fake-AO; shallow folds only read if the valleys are *dark*
CEREBELLUM_COL = hex_rgb(0xB57F76)
CEREBELLUM_GROOVE = hex_rgb(0x6E4038)
STEM_COL = hex_rgb(0xD9B49A)
CALLOSUM_COL = hex_rgb(0xC4A090)
HIPPO_COL = hex_rgb(0xC9A090)
HIPPO_GROOVE = hex_rgb(0x8E5E56)

# Local modelling frame: origin at the cerebrum centre, cm, +x left +y up +z anterior.
SX, SY, SZ = 7.05, 4.80, 8.30  # half-extents → 14.1 × 9.6 × 16.6 cm before displacement


def dist_point_seg(p, a, b):
    ab = b - a
    denom = ab.length_squared
    if denom < 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length


def valley(p, segs, width, depth):
    best = 1e9
    for a, b in segs:
        d = dist_point_seg(p, a, b)
        if d < best:
            best = d
    return depth * math.exp(-(best * best) / (2.0 * width * width))


def icosphere(subdivisions, radius):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    return bm


def hemisphere(side, seed):
    """One cerebral hemisphere. `side` = +1 anatomical left ( +x ), −1 right."""
    noise = make_noise3d(seed)
    bm = icosphere(5, 1.0)  # 5120 tris; medial verts become the fissure wall
    unit = [v.co.copy().normalized() for v in bm.verts]
    color_layer = bm.verts.layers.float_color.new("Color")

    central = [
        (Vector((0.5, 4.4, 1.7)), Vector((3.5, 4.7, 0.45))),
        (Vector((3.5, 4.7, 0.45)), Vector((6.45, 2.15, 0.1))),
        (Vector((6.45, 2.15, 0.1)), Vector((5.85, 0.15, 0.85))),
    ]
    sylvian = [
        (Vector((2.6, -1.35, 5.7)), Vector((6.5, 0.05, 3.0))),
        (Vector((6.5, 0.05, 3.0)), Vector((6.15, 1.2, -0.55))),
        (Vector((6.15, 1.2, -0.55)), Vector((5.0, 1.75, -3.8))),
    ]
    parieto_occip = [
        (Vector((0.55, 3.7, -5.3)), Vector((4.9, 2.65, -6.5))),
    ]

    for i, v in enumerate(bm.verts):
        dirn = unit[i]
        p = Vector((dirn.x * SX, dirn.y * SY, dirn.z * SZ))
        rear = max(0.0, -p.z / SZ)
        front = max(0.0, p.z / SZ)
        p.x *= 1.0 + 0.18 * rear - 0.10 * front
        if p.y < -2.4:
            p.y = -2.4 + (p.y + 2.4) * 0.18

        q = Vector((abs(p.x), p.y, p.z))
        warp = noise(p.x * 0.14, p.y * 0.14, p.z * 0.14)
        warp2 = noise(p.x * 0.14 + 11.0, p.y * 0.14 + 7.0, p.z * 0.14 + 3.0)
        ridge = ridged_fbm(
            noise,
            (q.x + warp * 1.25) * 0.58,
            (q.y + warp2 * 1.25) * 0.64,
            q.z * 0.30,
            octaves=3,
        )
        v_central = valley(q, central, 0.50, 1.0)
        v_sylv = valley(q, sylvian, 0.58, 1.0)
        v_po = valley(q, parieto_occip, 0.48, 1.0)
        ridge *= 1.0 - 0.90 * v_central
        ridge *= 1.0 - 0.92 * v_sylv
        ridge *= 1.0 - 0.72 * v_po

        tx = (abs(p.x) - 4.8) / 2.2
        ty = (p.y + 2.8) / 2.0
        tz = (p.z - 3.6) / 2.6
        temporal = math.exp(-(tx * tx + ty * ty + tz * tz))
        frontal = math.exp(-((p.z - 6.6) ** 2) / 9.0) * math.exp(-(p.y ** 2) / 16.0)

        amp = 1.20 * (ridge - 0.20) + 1.85 * temporal + 0.22 * frontal
        amp -= 1.70 * v_central
        amp -= 2.00 * v_sylv
        v.co = p + dirn * amp
        # Open the Sylvian as a lateral crack, not just a radial dent.
        v.co.x -= side * 0.70 * v_sylv
        v.co.y -= 0.22 * v_sylv
        # Temporal thumb: pull the lobe down-forward.
        v.co.y -= 0.80 * temporal
        v.co.z += 0.55 * temporal

        wall = 0.20
        if side * v.co.x < wall:
            v.co.x = side * wall
            ridge = min(ridge, 0.10)

        t = ridge * 1.45 - 0.05 * v_sylv - 0.05 * v_central
        if t < 0.0:
            t = 0.0
        elif t > 1.0:
            t = 1.0
        rgb = lerp_rgb(SULCUS, GYRUS, t)
        if side * v.co.x < 0.7:
            rgb = lerp_rgb(rgb, SULCUS, 0.25)
        v[color_layer] = (rgb[0], rgb[1], rgb[2], 1.0)

    bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.22, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, "HemiL" if side > 0 else "HemiR")


def cerebellum():
    """Flattened ovoid with HORIZONTAL folia (stacked corduroy) and a vermis notch."""
    bm = bmesh.new()
    # UV sphere: v-rings are already horizontal, so bands survive at modest density.
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=26, radius=1.0)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    color_layer = bm.verts.layers.float_color.new("Color")
    for v in bm.verts:
        p = v.co.copy()
        folia = math.sin(p.y * math.pi * 11.0 + 0.45 * p.z)
        vermis = math.exp(-(p.x * p.x) / 0.040)
        p *= 1.0 + 0.10 * folia * (1.0 - 0.75 * vermis)
        p.x *= 1.0 - 0.26 * vermis
        p.x *= 5.05
        p.y *= 2.20
        p.z *= 2.35
        v.co = p
        t = 0.5 + 0.5 * folia
        rgb = lerp_rgb(CEREBELLUM_GROOVE, CEREBELLUM_COL, t)
        if vermis > 0.35:
            rgb = lerp_rgb(rgb, CEREBELLUM_GROOVE, 0.65 * vermis)
        v[color_layer] = (rgb[0], rgb[1], rgb[2], 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_from_bm(bm, "Cerebellum")
    obj.location = (0.0, -4.40, -5.15)
    return obj


def brainstem():
    """One tapering loft: midbrain → pons belly (radius bump, anterior) → medulla.
    Sits in FRONT of the cerebellum, descending to meet the cord."""
    bm, layer = bm_with_color()
    pts = [
        Vector((0.0, -2.2, -1.55)),
        Vector((0.0, -3.4, -1.65)),
        Vector((0.0, -4.5, -1.55)),  # pons, anterior of the cerebellum
        Vector((0.0, -5.5, -1.70)),
        Vector((0.0, -6.6, -2.20)),
        Vector((0.0, -7.8, -2.85)),  # medulla
        Vector((0.0, -9.0, -3.45)),
    ]
    radii = [0.90, 1.00, 1.38, 1.55, 1.18, 0.90, 0.68]
    sampled, rads = resample_arc(pts, radii, 16)
    add_loft(bm, layer, sampled, rads, sides=10, color=STEM_COL, cap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, "Brainstem")


def corpus_callosum():
    """Slab in the fissure so the two hemispheres don't read as a see-through hole."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Color")
    mat = Matrix.Translation((0.0, 0.20, -0.40)) @ Matrix.Diagonal((0.42, 4.4, 6.4, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    rgba = (CALLOSUM_COL[0], CALLOSUM_COL[1], CALLOSUM_COL[2], 1.0)
    for v in bm.verts:
        v[layer] = rgba
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, "Callosum")


def one_hippocampus(side):
    """Seahorse as a single loft: thin snout → bulbous head → C-body → curling tail."""
    raw = [
        (3.35, 16.85, 3.55),  # snout tip bent down-forward, off the body axis
        (3.50, 17.15, 3.15),
        (3.70, 17.65, 2.45),
        (3.95, 18.15, 1.55),  # head
        (4.10, 18.55, 0.55),
        (4.00, 19.05, -0.45),
        (3.50, 19.60, -1.35),
        (2.75, 20.20, -1.95),
        (1.85, 20.90, -2.10),
        (1.10, 21.50, -1.45),
        (0.65, 21.90, -0.60),
    ]
    pts = [Vector((side * p[0], p[1], p[2])) for p in raw]
    radii = [0.14, 0.20, 0.42, 0.92, 0.70, 0.54, 0.40, 0.30, 0.22, 0.15, 0.10]
    curve = catmull_points(pts, 36)
    rads = []
    for i in range(len(curve)):
        t = i / (len(curve) - 1) * (len(radii) - 1)
        k = min(int(t), len(radii) - 2)
        f = t - k
        rads.append(radii[k] * (1 - f) + radii[k + 1] * f)
    bm, layer = bm_with_color()
    add_loft(bm, layer, curve, rads, sides=12, color=HIPPO_COL, rx=1.18, ry=0.84, cap=True)
    # Pes hippocampi: 3 shallow grooves on the head (fattest third).
    head = pts[3]
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        d = (v.co - head).length
        if d < 1.2:
            rel = v.co - head
            ang = math.atan2(rel.y, rel.z)
            groove = math.sin(ang * 3.0 + (0.4 if side > 0 else -0.4))
            if rel.length > 1e-6 and groove > 0.2:
                v.co -= rel.normalized() * (0.11 * groove * (1.2 - d))
                rgb = lerp_rgb(HIPPO_COL, HIPPO_GROOVE, 0.55)
                v[layer] = (rgb[0], rgb[1], rgb[2], 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, "HippoL" if side > 0 else "HippoR")


def build_brain():
    left = hemisphere(+1, 0xB10)
    right = hemisphere(-1, 0xB11)
    cb = cerebellum()
    stem = brainstem()
    cc = corpus_callosum()
    bpy.context.view_layer.update()
    # Apply cerebellum location before join.
    bpy.ops.object.select_all(action="DESELECT")
    cb.select_set(True)
    bpy.context.view_layer.objects.active = cb
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    brain = join_objects(left, [right, cb, stem, cc])
    brain.name = "brain"
    # Pitch nose-down and sit at the reference centre, then bake cm → scene units.
    apply_body_transform(brain, (0.0, 22.0, -1.0), rotation_xyz_deg=(-10.0, 0.0, 0.0))
    tris = count_tris(brain)
    print(f"[brain] joined {tris} triangles")
    if tris > TRI_BUDGET:
        decimate_to(brain, TRI_BUDGET)
    return brain


def build_hippocampus():
    left = one_hippocampus(+1)
    right = one_hippocampus(-1)
    hip = join_objects(left, [right])
    hip.name = "hippocampus"
    # Already in world cm; bake scale only (position is anatomical).
    apply_body_transform(hip, (0.0, 0.0, 0.0), rotation_xyz_deg=(0.0, 0.0, 0.0))
    print(f"[hippocampus] {count_tris(hip)} triangles")
    return hip


def main():
    clear_scene()
    brain = build_brain()
    export_glb(brain, "brain.glb")
    render_look("/tmp/brain-look/brain", views=4, vertex_color=True)

    clear_scene()
    hip = build_hippocampus()
    export_glb(hip, "hippocampus.glb")
    render_look("/tmp/brain-look/hippocampus", views=4, vertex_color=True)


if __name__ == "__main__":
    main()
