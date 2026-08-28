# nervous.py — spinal cord + cauda equina + segmental peripheral nerve tree.
# The anatomical brain lives in brain.glb; this file is the cord and the tree that
# hangs off it. Cream-yellow: the atlas convention that carries recognition on its own.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/nervous.py
#
# ANATOMY (ANATOMY-REFERENCE.md):
#   cord 43–45 cm, Ø 1–1.5 cm, follows the spine S-curve at z ≈ −8.5
#   ends at L1/L2 (0, −27, −8); cauda equina splays below to the sacrum
#   cervical enlargement y −1, lumbar enlargement y −22
#   brachial plexus → arm; intercostal hoops; sciatic down the back of each leg; vagus
#
# DETERMINISM: no random. Forks, never T-junctions. Everything tapers.
import bmesh
import math
import os
import sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neuro_lib import (
    add_loft, apply_body_transform, bm_with_color, count_tris, export_glb,
    hex_rgb, mesh_from_bm, resample_arc, render_look, clear_scene,
)

TRI_BUDGET = 5500
# Atelier-muted zones: ivory cord, dusty yellow nerves, warmer roots, maroon artery.
CORD = hex_rgb(0xEFE6D8)       # ivory white-matter
NERVE = hex_rgb(0xE2D09A)      # dusty cream-yellow
ROOT = hex_rgb(0xD4C4A8)       # warmer khaki at the ladder
CAUDA = hex_rgb(0xF2EADC)      # paler ivory splay
SCIATIC = hex_rgb(0xD9C48A)    # slightly deeper yellow on the thick trunks
ARTERY = hex_rgb(0x6B3A4E)     # anterior spinal — the surface-vessel cue


def spine_point(y):
    """S-curve of the vertebral canal. Catmull-ish through the reference waypoints.
    (0,+13,−8), (0,+1,−8.5), (0,−12,−11), (0,−23,−10), (0,−33,−7), (0,−40,−9), (0,−49,−12)
    Cord itself only runs to y = −27; we still need the curve below for the cauda.
    """
    keys = [
        (13.0, -7.6),
        (1.0, -8.5),
        (-12.0, -11.0),
        (-23.0, -10.0),
        (-27.0, -9.2),
        (-33.0, -7.0),
        (-40.0, -9.0),
        (-49.0, -12.0),
    ]
    if y >= keys[0][0]:
        return Vector((0.0, y, keys[0][1]))
    if y <= keys[-1][0]:
        return Vector((0.0, y, keys[-1][1]))
    for i in range(len(keys) - 1):
        y0, z0 = keys[i]
        y1, z1 = keys[i + 1]
        if y1 <= y <= y0:
            f = (y0 - y) / (y0 - y1)
            # Smoothstep so the S doesn't kink.
            f = f * f * (3.0 - 2.0 * f)
            return Vector((0.0, y, z0 + (z1 - z0) * f))
    return Vector((0.0, y, -9.0))


def cord_radius(y):
    """Cervical Ø 1.4 at y −1 ± 4; lumbar Ø 1.3 at y −22 ± 3; otherwise ~1.2; conus tapers."""
    r = 0.68
    # cervical enlargement
    dc = (y + 1.0) / 4.5
    r += 0.14 * math.exp(-(dc * dc))
    # lumbar enlargement
    dl = (y + 22.0) / 3.2
    r += 0.12 * math.exp(-(dl * dl))
    # conus medullaris: sharp taper over the last ~4 cm
    if y < -23.0:
        t = (-23.0 - y) / 4.0
        r *= max(0.22, 1.0 - 0.78 * t)
    return r


def add_fork(bm, layer, origin, via, dest, r0, r1, r2, sides, stations_a, stations_b, color):
    """Two-segment fork (never a T): origin → via → dest, tapering."""
    a, ra = resample_arc([origin, via], [r0, r1], stations_a)
    add_loft(bm, layer, a, ra, sides=sides, color=color, cap=True)
    b, rb = resample_arc([via, dest], [r1, r2], stations_b)
    add_loft(bm, layer, b, rb, sides=sides, color=color, cap=True)


def build_cord(bm, layer):
    ys = []
    y = 13.0
    while y >= -27.0:
        ys.append(y)
        y -= 1.15
    ys.append(-27.0)
    pts = [spine_point(y) for y in ys]
    # Nudge the top of the cord to meet the brainstem (z ≈ −5 at y +13 in the reference,
    # canal at z ≈ −7.6). Blend over the first few centimetres.
    for i, p in enumerate(pts):
        if p.y > 8.0:
            f = (p.y - 8.0) / 5.0
            p.z += ( -5.4 - p.z) * (f * f)
    radii = [cord_radius(p.y) for p in pts]
    add_loft(bm, layer, pts, radii, sides=8, color=CORD, cap=True)
    # Anterior spinal artery: a raised maroon thread down the front of the cord.
    art = []
    y = 12.4
    while y >= -26.4:
        p = spine_point(y)
        art.append(Vector((0.0, p.y, p.z + 0.62)))
        y -= 1.8
    add_loft(bm, layer, art, [0.16] * len(art), sides=5, color=ARTERY, cap=True)
    return pts


def build_cauda(bm, layer):
    """Horse-tail splay from the conus (L1/L2) down the lumbar canal to the sacrum."""
    conus = spine_point(-26.6)
    n = 9
    for i in range(n):
        ang = i * 2.399963  # golden angle, deterministic
        pts = []
        rs = []
        length = 18.0 + (i % 4) * 1.7
        stations = 9
        for k in range(stations):
            t = k / (stations - 1)
            spread = (t * t) * (1.35 + 0.25 * (i % 3))
            y = conus.y - t * length
            base = spine_point(y)
            x = math.cos(ang) * spread
            z = base.z + math.sin(ang) * spread * 0.55
            # Gentle undulation so the tail isn't a bundle of rulers.
            x += 0.18 * math.sin(t * 5.0 + ang)
            z += 0.10 * math.cos(t * 4.0 + ang * 0.7)
            pts.append(Vector((x, y, z)))
            rs.append(0.13 * (1.0 - 0.55 * t))
        add_loft(bm, layer, pts, rs, sides=4, color=CAUDA, cap=True)
    # Filum terminale: single thin midline thread to the coccyx.
    filum = [spine_point(-27.0), spine_point(-38.0), spine_point(-49.0)]
    filum[0] = Vector((0.0, -27.0, spine_point(-27.0).z))
    add_loft(bm, layer, filum, [0.09, 0.07, 0.05], sides=4, color=CAUDA, cap=True)


def build_rootlets(bm, layer):
    """Segmental ladder: paired roots leaving the cord at each modelled level."""
    # Cervical 8, thoracic every other (6 of 12), lumbar 5, sacral 3 — enough to read as 31-ish.
    levels = []
    # C1..C8: y +13 → +1, ~1.5 cm
    for i in range(8):
        levels.append(13.0 - i * 1.5)
    # T2, T4, T6, T8, T10, T12
    for y in (-3.0, -8.0, -12.5, -16.5, -20.0, -23.5):
        levels.append(y)
    # L1..L5
    for i in range(5):
        levels.append(-26.0 - i * 2.4)
    # S1..S3 (from the cauda region — roots already descending)
    for i in range(3):
        levels.append(-38.5 - i * 2.2)

    for y in levels:
        origin = spine_point(y)
        # Roots exit slightly in front of the spinous process, left and right.
        for side in (-1.0, 1.0):
            # Length and drop: cervical/lumbar roots drop more (they travel to plexuses).
            drop = 1.1 if y > 0 else 1.6 if y > -24 else 2.8
            out = 1.55 if y > -24 else 2.1
            dest = Vector((side * out, y - drop, origin.z + 0.4))
            mid = Vector((side * out * 0.55, y - drop * 0.35, origin.z + 0.15))
            r0 = 0.16 if y > -24 else 0.14
            add_loft(
                bm, layer,
                [origin + Vector((side * 0.45, 0.0, 0.05)), mid, dest],
                [r0, r0 * 0.9, r0 * 0.7],
                sides=4, color=ROOT, cap=True,
            )


def build_brachial(bm, layer):
    """Brachial plexus: exits at (±2, 0, −8), behind the clavicle to the armpit, down the arm.
    Forks into median/ulnar/radial at the elbow; three short palmar twigs."""
    for side in (-1.0, 1.0):
        # Roots gathered from C5–T1 (y ~ +6 to −1) into a plexus web.
        plexus_in = [
            spine_point(6.0) + Vector((side * 1.6, 0.0, 0.2)),
            spine_point(3.0) + Vector((side * 1.8, 0.0, 0.2)),
            spine_point(0.0) + Vector((side * 2.0, 0.0, 0.2)),
            spine_point(-2.0) + Vector((side * 1.7, 0.0, 0.15)),
        ]
        armpit = Vector((side * 16.0, -6.0, -2.0))
        mid_clav = Vector((side * 9.0, -2.2, -4.5))
        for src in plexus_in:
            add_loft(
                bm, layer, [src, mid_clav, armpit],
                [0.18, 0.22, 0.28], sides=5, color=NERVE, cap=True,
            )
        # Main cable down the arm.
        shoulder = Vector((side * 19.0, -1.0, -1.0))
        elbow = Vector((side * 22.0, -32.0, -2.0))
        # A via so the cable doesn't T off the armpit.
        via_arm = Vector((side * 18.5, -14.0, -1.6))
        add_loft(
            bm, layer, [armpit, shoulder, via_arm, elbow],
            [0.30, 0.28, 0.24, 0.22], sides=6, color=NERVE, cap=True,
        )
        # Three forks at the elbow: median, ulnar, radial.
        wrist = Vector((side * 24.0, -57.0, 1.0))
        # median (central)
        add_loft(
            bm, layer,
            [elbow, Vector((side * 23.0, -44.0, -0.4)), wrist],
            [0.16, 0.14, 0.12], sides=5, color=NERVE, cap=True,
        )
        # ulnar (medial / posterior)
        add_loft(
            bm, layer,
            [elbow, Vector((side * 21.2, -45.0, -1.6)), Vector((side * 23.2, -57.5, 0.2))],
            [0.14, 0.12, 0.10], sides=5, color=NERVE, cap=True,
        )
        # radial (lateral / posterior)
        add_loft(
            bm, layer,
            [elbow, Vector((side * 23.4, -44.0, -2.4)), Vector((side * 24.6, -56.5, -0.6))],
            [0.14, 0.12, 0.10], sides=5, color=NERVE, cap=True,
        )
        # Three palmar twigs (not five — budget; still reads as a hand splay).
        palm = wrist
        for k, dx in enumerate((-1.6, 0.0, 1.6)):
            tip = Vector((side * 25.0 + dx * 0.15, -72.0 - k * 0.4, 1.6 + 0.3 * k))
            add_loft(
                bm, layer, [palm, Vector((palm.x + side * 0.4 + dx * 0.4, -64.0, 1.4)), tip],
                [0.08, 0.07, 0.05], sides=4, color=NERVE, cap=True,
            )


def rib_arc(side, y_attach, z_attach, width, depth, drop, stations=12):
    """Half-hoop from the vertebra, out and around, sloping down ~40° to the sternum line."""
    pts = []
    for i in range(stations):
        t = i / (stations - 1)  # 0 at spine, 1 at front
        ang = t * math.pi * 0.92
        x = side * math.sin(ang) * width
        z = z_attach + (1.0 - math.cos(ang)) * (depth * 0.5) + t * (8.0 - z_attach) * 0.15
        # Front end is 3–5 cm lower than the spine attachment.
        y = y_attach - drop * (t * t)
        # Don't quite reach the midline in front (costal cartilage gap).
        if t > 0.88:
            x = side * max(abs(x), 1.2)
        pts.append(Vector((x, y, z)))
    return pts


def build_intercostals(bm, layer):
    """A handful of hoop-like intercostal nerves — the ladder rungs of the gestalt."""
    # Ribs 2,4,6,8,10. Spine attachments from y +1 (rib 1) to −25 (rib 12).
    specs = [
        # y_attach, width, depth, drop
        (-1.5, 8.5, 9.0, 3.2),
        (-6.5, 11.5, 10.5, 3.8),
        (-11.5, 13.5, 11.5, 4.2),
        (-16.5, 13.8, 11.0, 4.6),
        (-21.5, 12.0, 9.5, 4.0),
    ]
    for y_a, width, depth, drop in specs:
        attach = spine_point(y_a)
        for side in (-1.0, 1.0):
            pts = rib_arc(side, y_a, attach.z, width, depth, drop, stations=11)
            # Start at the cord, not the vertebra centre.
            pts[0] = attach + Vector((side * 0.7, -0.4, 0.1))
            radii = [0.11] * 3 + [0.10] * 4 + [0.08] * 4
            add_loft(bm, layer, pts, radii, sides=5, color=NERVE, cap=True)


def build_sciatic(bm, layer):
    """Lumbar/sacral plexus → sciatic, the body's thickest nerve, down the back of each leg."""
    for side in (-1.0, 1.0):
        # Plexus web at (±4, −38, −7)
        sources = []
        for y in (-31.0, -33.5, -36.0, -38.5, -41.0):
            sources.append(spine_point(y) + Vector((side * 1.8, 0.0, 0.15)))
        web = Vector((side * 4.0, -38.0, -7.0))
        exit_pelvis = Vector((side * 8.0, -46.0, -8.0))
        for src in sources:
            add_loft(
                bm, layer, [src, web, exit_pelvis],
                [0.16, 0.22, 0.34], sides=5, color=NERVE, cap=True,
            )
        # Sciatic trunk: (±8, −46, −8) → (±9, −60, −6) → knee (±9, −93, −5)
        mid_thigh = Vector((side * 9.0, -60.0, -6.0))
        knee = Vector((side * 9.0, -93.0, -5.0))
        add_loft(
            bm, layer, [exit_pelvis, mid_thigh, knee],
            [0.38, 0.34, 0.28], sides=6, color=SCIATIC, cap=True,
        )
        # Fork at the knee into tibial (posterior) and common peroneal (lateral).
        foot_tib = Vector((side * 8.4, -126.0, -3.6))
        foot_per = Vector((side * 10.2, -124.0, -1.8))
        add_loft(
            bm, layer,
            [knee, Vector((side * 8.6, -110.0, -4.4)), foot_tib],
            [0.18, 0.15, 0.11], sides=5, color=SCIATIC, cap=True,
        )
        add_loft(
            bm, layer,
            [knee, Vector((side * 10.4, -108.0, -3.2)), foot_per],
            [0.16, 0.13, 0.10], sides=5, color=SCIATIC, cap=True,
        )


def build_vagus(bm, layer):
    """Thin pair from the brainstem down the neck beside the trachea, fanning onto heart/stomach."""
    for side in (-1.0, 1.0):
        pts = [
            Vector((side * 0.9, 13.0, -4.8)),
            Vector((side * 1.6, 8.0, -3.2)),
            Vector((side * 2.0, 2.0, -3.0)),
            Vector((side * 2.1, -6.0, -2.6)),
            Vector((side * 2.4, -12.0, -1.4)),  # heart fan
        ]
        add_loft(bm, layer, pts, [0.11, 0.10, 0.10, 0.09, 0.08], sides=5, color=NERVE, cap=True)
        # Fan onto the heart (left of centre) and a slip toward the stomach.
        heart = Vector((side * 2.8, -15.5, 1.5))
        add_loft(bm, layer, [pts[-1], heart], [0.08, 0.06], sides=4, color=NERVE, cap=True)
        if side > 0:
            stomach = Vector((4.5, -20.0, 1.2))
            add_loft(bm, layer, [pts[-1], Vector((3.2, -18.0, 0.2)), stomach], [0.07, 0.06, 0.05], sides=4, color=NERVE, cap=True)


def main():
    clear_scene()
    bm, layer = bm_with_color()
    build_cord(bm, layer)
    build_cauda(bm, layer)
    build_rootlets(bm, layer)
    build_brachial(bm, layer)
    build_intercostals(bm, layer)
    build_sciatic(bm, layer)
    build_vagus(bm, layer)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_from_bm(bm, "nervous")
    apply_body_transform(obj, (0.0, 0.0, 0.0))
    tris = count_tris(obj)
    print(f"[nervous] {tris} triangles")
    if tris > TRI_BUDGET:
        # Do NOT decimate a nerve tree — thin tubes vanish. Truncating the budget
        # here is a reportable gap; we keep the silhouette.
        print(f"[nervous] WARNING over budget by {tris - TRI_BUDGET} (not decimating tubes)")
    export_glb(obj, "nervous.glb")
    render_look("/tmp/brain-look/nervous", views=4, vertex_color=True, single=(0.91, 0.85, 0.59))


if __name__ == "__main__":
    main()
