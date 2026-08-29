# skeleton.py — SUPERSEDED. assets/organs/skeleton.glb now comes from Z-Anatomy via
# tools/blender/recipes/skeleton.json. Running this file OVERWRITES that asset with the
# procedural build; don't, unless you mean to.
#
# Both were rendered side by side at the same 6,120 triangles. This one passed its gate and
# the lofting technique it demonstrates is still the right one where no atlas has the part
# (BUILD-NOTES 12.13) — but Z-Anatomy has 99 real named bones, and a real skeleton beats a
# well-made diagram of one. Kept for the record and for the technique.
#
# skeleton.py — axial skeleton: S-curved vertebral column, 12 rib pairs sweeping forward and
# DOWN to the sternum with the costal arch, plus pelvis, clavicles and scapulae.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/skeleton.py
# Look: tools/blender/look.sh skeleton
#
# WHAT MAKES IT READ AS A SKELETON (ANATOMY-REFERENCE section 7 recognition features):
#   1. a repeating vertebra-disc chain that S-curves in z — cervical lordosis (z -8),
#      thoracic kyphosis (z -11), lumbar lordosis (z -7), sacrum sweeping back to z -12.
#      A straight rod reads as a pole; the S-curve reads as a spine.
#   2. rib pairs hooping around an elliptical cage and sloping DOWNWARD front-relative-to-back
#      (3 cm at rib 1, ~8 cm at rib 12). The downward sweep is the cue, not the rib count.
#   3. the COSTAL ARCH: the cartilages of ribs 8-10 fused into one margin climbing medially
#      onto rib 7's, apex at the xiphoid — the upside-down V under the chest.
#   4. a sternum plate with the clavicles winging off the top out to the acromion.
#   5. floating ribs 11-12 that stop in mid-air and never reach the front.
#
# Ribs are swept around a real cage ELLIPSE rather than through hand-placed waypoints: the
# first iteration used five authored points per rib and rendered as a stack of flat bars
# (a fish skeleton) because the sweep never curved smoothly from spine to sternum.
#
# DETERMINISM: no randomness. Every coordinate is authored or derived arithmetically.
import bpy
import bmesh
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bonekit import (B, BONE, CARTILAGE, DISC, RECESS, bake_zone_colors, ball, bone_tube,
                      clear_scene, curves_to_mesh, enforce_budget, export, join_all,
                      oval_profile, scale_to_scene, seg, slab, smooth, strip_slab, tri_count,
                      zone_material, zone_object)

TAG = "skeleton"
TRI_BUDGET = 6200  # BUILD-NOTES 12.5, item 11 (ribcage + sternum + spine)

# --- the spine's S-curve, as z(y) through the reference's control points -------------------
SPINE_YZ = [(13.0, -8.0), (1.0, -8.5), (-12.0, -11.0), (-23.0, -10.0),
            (-33.0, -7.0), (-40.0, -9.0), (-49.0, -12.0)]


def spine_z(y):
    """Catmull-Rom through SPINE_YZ, parameterised on y. Deterministic, monotone in y."""
    pts = SPINE_YZ
    y = max(min(y, pts[0][0]), pts[-1][0])
    for i in range(len(pts) - 1):
        y0, z0 = pts[i]
        y1, z1 = pts[i + 1]
        if y0 >= y >= y1:
            t = 0.0 if y0 == y1 else (y0 - y) / (y0 - y1)
            zm1 = pts[i - 1][1] if i > 0 else z0
            z2 = pts[i + 2][1] if i + 2 < len(pts) else z1
            t2, t3 = t * t, t * t * t
            return 0.5 * ((2 * z0) + (-zm1 + z1) * t
                          + (2 * zm1 - 5 * z0 + 4 * z1 - z2) * t2
                          + (-zm1 + 3 * z0 - 3 * z1 + z2) * t3)
    return pts[-1][1]


def body_radius(y):
    """Vertebral body radius: cervical 1.25 cm -> lumbar 2.25 cm (ref: 2.5 -> 4.5 cm dia)."""
    t = max(0.0, min(1.0, (13.0 - y) / 56.0))
    return 1.25 + 1.0 * t


# --- vertebral column ----------------------------------------------------------------------
def vertebra_levels():
    """C1..L5 as (y, gap). Cervical 1.9 cm, thoracic 2.33 cm, lumbar 3.3 cm per the reference."""
    levels = []
    y = 13.0
    for _ in range(7):          # cervical
        levels.append((y, 1.9))
        y -= 1.9
    y = 1.0
    for _ in range(12):         # thoracic — one per rib pair
        levels.append((y, 2.33))
        y -= 2.33
    y = -27.9
    for _ in range(5):          # lumbar
        levels.append((y, 3.3))
        y -= 3.3
    return levels


def build_spine(bm, bm_disc):
    """Bone and DISC go into separate bmeshes so the disc spaces can carry their own colour.
    The reference's first recognition feature is a "vertebra-DISC chain"; with a plain gap
    between drums that chain reads as a stack of beads, and the alternation is the whole cue."""
    levels = vertebra_levels()
    for idx, (y, gap) in enumerate(levels):
        z = spine_z(y)
        r = body_radius(y)
        zb = z + 2.0                       # the vertebral BODY sits ~2 cm anterior of the canal
        # drum-shaped body, leaving a ~0.5 cm disc gap between levels
        seg(bm, (0.0, y + gap * 0.39, zb), (0.0, y - gap * 0.39, zb), r * 0.96, r * 0.96, 8)
        # spinous process — the posterior blade, angled DOWN as well as back. Short in the
        # neck, long and steeply overlapping through the thorax, blunt in the lumbar spine.
        if y > 1.5:
            reach, thick = 1.9, 0.42
        elif y > -27.0:
            reach, thick = 3.9, 0.6
        else:
            reach, thick = 3.2, 0.72
        # The tip is held at z - 1.8: the reference puts spinous processes at z ~ -12 against a
        # back skin surface at z ~ -11, so taken literally they poke out of the body. Reaching
        # DOWN rather than back keeps the overlapping-shingle look without the overhang.
        seg(bm, (0.0, y - gap * 0.02, zb - r * 0.7), (0.0, y - reach * 0.6, z - 1.2),
            thick, thick * 0.55, 5)
        # transverse processes — where the ribs articulate
        for s in (-1.0, 1.0):
            seg(bm, (s * r * 0.5, y, zb - r * 0.5), (s * (r + 1.55), y + 0.3, z - 0.4),
                0.52, 0.36, 4)
        # the disc filling the gap down to the next level, slightly inset so its darker band
        # reads as a groove rather than as part of the drum above it
        if idx + 1 < len(levels):
            y2, gap2 = levels[idx + 1]
            top, bot = y - gap * 0.39, y2 + gap2 * 0.39
            if top - bot > 0.05:
                r2 = body_radius(y2)
                seg(bm_disc, (0.0, top, zb), (0.0, bot, spine_z(y2) + 2.0),
                    r * 0.88, r2 * 0.88, 6)


# --- ribcage ---------------------------------------------------------------------------------
# Cage half-width per rib: 6 cm at rib 1, max 14 cm at ribs 8-9, tapering after (reference 7).
RIB_HALF_WIDTH = [6.0, 8.8, 10.8, 12.2, 13.1, 13.7, 14.0, 14.0, 13.9, 13.4, 12.2, 10.0]
# Anterior reach of the cage at each rib level: the cage tucks back sharply below rib 7.
RIB_FRONT_Z = [7.8, 8.5, 8.7, 8.6, 8.4, 8.0, 7.4, 6.4, 5.0, 3.4, 1.6, -0.4]
# Where each rib's BONE ends. Ribs 1-7 come almost to the sternum; 8-10 stop out on the flank
# and hand over to the costal margin; 11-12 stop in mid-air.
RIB_END_X = [2.6, 2.9, 3.2, 3.5, 3.8, 4.1, 4.5, 8.6, 9.8, 10.4, 10.6, 8.8]
RIB_DROP = [3.0, 3.5, 4.1, 4.7, 5.2, 5.6, 6.0, 6.6, 7.2, 7.8, 6.0, 5.0]


def rib_curve(i, side, samples=8):
    """Sweep rib i around the cage ellipse at its level, from the transverse process round
    to its anterior end, dropping in y as it comes forward."""
    y0 = 1.0 - i * 2.35
    zsp = spine_z(y0)
    w = RIB_HALF_WIDTH[i]
    # Posterior bulge held to 1.2 cm: at 2.3 the cage reached z -13.5, outside the skin
    # envelope's flat back at z -11, and 21 cm of cage depth is what the reference asks for.
    back_z = zsp - (0.4 + 0.7 * min(1.0, i / 3.0))
    front_z = RIB_FRONT_Z[i]
    zc = (back_z + front_z) * 0.5
    d = (front_z - back_z) * 0.5
    drop = RIB_DROP[i]
    # theta measured from the anterior midline: pi = spine, 0 = sternum.
    th0 = math.pi - math.asin(min(1.0, 2.3 / w))
    th1 = math.asin(min(1.0, RIB_END_X[i] / w))
    if i >= 10:                       # floating ribs: quit out on the flank
        th1 = 1.15
    pts, rad, tilt = [], [], []
    for k in range(samples):
        t = k / (samples - 1.0)
        th = th0 + (th1 - th0) * t
        x = w * math.sin(th)
        z = zc + d * math.cos(th)
        # most of the downward slope happens as the rib comes forward
        y = y0 - drop * (t ** 1.45)
        pts.append((side * x, y, z))
        # ribs are thin at the neck, broadest at the angle, tapering at the costal end
        rad.append(0.78 + 0.34 * math.sin(math.pi * min(1.0, t * 1.25)))
        # a real rib TWISTS along its arc: the flat face rotates from near-vertical at the
        # angle to obliquely outward at the costal end. Without it the sweep reads as an
        # extruded rectangle bent into a hoop.
        tilt.append(side * 0.44 * (t ** 1.3))
    pts[0] = (side * 2.3, y0 + 0.2, zsp + 0.2)   # seat the head on the transverse process
    rad[0] = 1.05
    return pts, rad, tilt


def rib_front(i, side):
    return rib_curve(i, side)[0][-1]


def sternum_stations():
    """(y, half-width, front z). Manubrium wide at the top, xiphoid a point at the bottom."""
    return [(-1.0, 2.75, 8.7), (-4.5, 2.45, 8.6), (-7.0, 2.05, 8.4),
            (-12.0, 2.1, 7.8), (-16.5, 1.55, 7.2), (-19.5, 0.55, 6.8)]


def sternum_attach(i):
    """Where rib i's cartilage meets the sternum: rib 1 at the manubrium, rib 7 at the xiphoid."""
    t = i / 6.0
    return (1.6 + 0.6 * (1.0 - t), -1.0 - t * 17.5, 8.6 - t * 1.6)


def build_ribcage(profile):
    """Returns (bone, cartilage). The costal cartilages are a DIFFERENT MATERIAL from the ribs —
    pale blue-white against ivory — and separating them is what turns twelve hoops into a
    ribcage with a cartilage frame around its opening."""
    objs, cart = [], []
    for side in (-1.0, 1.0):
        for i in range(12):
            pts, rad, tilt = rib_curve(i, side)
            objs.append(bone_tube(f"Rib{i}_{int(side)}", pts, rad, tilts=tilt,
                                  profile=profile, twist_z_up=True))
        # ribs 1-7: short costal cartilage bars straight to the sternum (the true ribs)
        for i in range(7):
            a = rib_front(i, side)
            b = sternum_attach(i)
            cart.append(bone_tube(f"Cart{i}_{int(side)}", [a, b], [0.72, 0.66]))
        # THE COSTAL ARCH. Ribs 8-10's cartilages fuse into one continuous margin that climbs
        # medially onto rib 7's and meets its twin at the xiphoid. This upside-down V under the
        # chest is the single strongest "that is a ribcage" cue, so it gets its own thick sweep.
        margin = [rib_front(9, side), rib_front(8, side), rib_front(7, side),
                  rib_front(6, side),
                  (side * 2.6, -20.6, 7.4), (side * 0.7, -19.7, 6.9)]
        cart.append(bone_tube(f"CostalMargin_{int(side)}", margin,
                              [0.7, 0.78, 0.86, 0.9, 0.82, 0.7]))
    return objs, cart


def build_sternum(bm):
    st = sternum_stations()
    rings = []
    for (y, hw, zf) in st:
        zb = zf - 1.15
        rings.append([B(hw, y, zf), B(-hw, y, zf), B(-hw, y, zb), B(hw, y, zb)])
    verts = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a, b in zip(verts, verts[1:]):
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(tuple(verts[0]))
    bm.faces.new(tuple(reversed(verts[-1])))


# --- shoulder girdle -------------------------------------------------------------------------
def build_clavicles():
    """S-curved in the horizontal plane: medial third convex forward, lateral third concave —
    winging off the top of the sternum out to the acromion at (+/-20, +1, -1)."""
    objs = []
    for side in (-1.0, 1.0):
        # Held ~0.5 cm lower than the reference's y +1: a clavicle really does lie directly
        # under the skin, and at the authored height its upper surface broke through the
        # sloping shoulder and showed as two pale slivers in the combined render.
        pts = [(side * 1.7, -0.6, 8.2), (side * 5.5, 0.1, 8.4), (side * 10.0, 0.4, 6.4),
               (side * 15.0, 0.5, 2.6), (side * 18.6, 0.2, -1.2)]
        objs.append(bone_tube(f"Clavicle_{int(side)}", pts, [0.9, 0.8, 0.7, 0.68, 0.82]))
    return objs


def build_scapulae(bm, bm_joint):
    """Flat triangular blades riding the OUTSIDE of the posterior cage (the first iteration put
    them inside it, where they showed through the rib gaps as two big wings), plus the acromion
    strut out to the clavicle and the glenoid ball the humerus sits in."""
    for s in (-1.0, 1.0):
        outline = [
            (s * 3.4, -2.0, -10.9),     # superior medial angle
            (s * 4.4, -16.6, -11.3),    # medial border, down to the inferior angle
            (s * 8.4, -18.2, -10.9),    # inferior angle
            (s * 13.6, -8.0, -9.2),    # lateral border, up toward the glenoid
            (s * 15.6, -2.8, -8.6),    # glenoid corner
        ]
        if s > 0:
            outline = list(reversed(outline))
        slab(bm, outline, 0.55)
        seg(bm, (s * 15.4, -2.6, -8.6), (s * 18.4, 0.3, -1.8), 0.85, 0.75, 6)  # acromion strut
        ball(bm_joint, (s * 17.6, -2.4, -2.8), 1.6, 1)                          # glenoid


# --- pelvis -----------------------------------------------------------------------------------
# The iliac crest (upper/anterior border of the blade) and the arcuate line below it. Lofting a
# strip BETWEEN these two curves is what gives the blade its outward flare: the first iteration
# authored one flat polygon whose normal pointed upward, and it rendered as a shark fin.
ILIAC_CREST = [(4.6, -41.0, -9.6),    # posterior superior iliac spine
               (9.0, -39.4, -5.6),
               (12.4, -38.8, -0.8),   # crest apex, widest (+/-14 at y -40 per the reference)
               (13.2, -39.2, 2.6),
               (11.6, -40.8, 5.8),    # anterior superior iliac spine
               (9.4, -44.4, 5.4)]     # anterior inferior iliac spine
ILIAC_ARCUATE = [(4.2, -45.0, -7.8),  # greater sciatic notch
                 (5.6, -46.4, -4.6),
                 (6.6, -47.4, -1.4),
                 (7.4, -47.8, 0.8),
                 (8.0, -47.4, 2.6),   # acetabular rim
                 (8.8, -46.6, 4.4)]


def build_pelvis(bm, bm_joint):
    """A basin, not two triangles: iliac blades flaring to +/-13 at the crest, a sacral wedge
    plate between them, and the pubic/ischial ring round the obturator foramen."""
    # sacrum: a flat wedge tilting back as it descends to the coccyx, not a cone
    slab(bm, [(4.6, -41.2, -9.2), (3.8, -45.0, -10.2), (1.6, -49.4, -10.4),
              (-1.6, -49.4, -10.4), (-3.8, -45.0, -10.2), (-4.6, -41.2, -9.2)], 2.0)
    for s in (-1.0, 1.0):
        crest = [(s * p[0], p[1], p[2]) for p in ILIAC_CREST]
        arc = [(s * p[0], p[1], p[2]) for p in ILIAC_ARCUATE]
        if s > 0:
            crest, arc = arc, crest          # keep the winding consistent across the mirror
        strip_slab(bm, crest, arc, 1.0)
        ball(bm_joint, (s * 8.0, -48.0, 0.2), 2.7, 1)                           # acetabulum
        # superior pubic ramus -> symphysis -> inferior ramus -> ischium: the closed ring
        # around the obturator foramen, which is what makes a pelvis unmistakably a pelvis.
        seg(bm, (s * 7.4, -48.8, 1.4), (s * 3.6, -50.0, 4.6), 1.2, 0.9, 6)
        seg(bm, (s * 3.6, -50.0, 4.6), (s * 0.8, -50.6, 4.4), 0.9, 1.0, 6)
        seg(bm, (s * 8.0, -49.6, -1.2), (s * 6.6, -54.2, -2.0), 1.6, 1.25, 6)   # ischial body
        ball(bm_joint, (s * 6.6, -54.4, -2.0), 1.5, 1)                          # tuberosity
        seg(bm, (s * 6.6, -54.2, -2.0), (s * 2.6, -52.6, 3.0), 1.05, 0.85, 6)   # inferior ramus
        seg(bm, (s * 2.6, -52.6, 3.0), (s * 0.8, -50.8, 4.2), 0.85, 0.95, 6)


def main():
    clear_scene()

    # Ribs get a flat oval cross-section (~1.4 cm tall x 0.55 cm thick) held upright by the
    # curve's Z_UP twist mode. A round rib reads as wire; a flat one reads as bone.
    profile = oval_profile("RibProfile", 0.29, 0.66, points=8)

    # FOUR MATERIAL ZONES, each built into its own bmesh and joined at the end. Every zone is a
    # real anatomical material, not a decorative tint: cortical bone, the costal and articular
    # cartilage that is genuinely a different tissue, the fibrous disc spaces, and the darker
    # cancellous bone exposed in a joint socket.
    bm_bone, bm_disc, bm_joint = bmesh.new(), bmesh.new(), bmesh.new()
    build_spine(bm_bone, bm_disc)
    build_sternum(bm_bone)
    build_scapulae(bm_bone, bm_joint)
    build_pelvis(bm_bone, bm_joint)
    solid = zone_object(bm_bone, "CorticalBone", BONE)
    discs = zone_object(bm_disc, "Discs", DISC)
    joints = zone_object(bm_joint, "JointSockets", RECESS)

    ribs, cartilage = build_ribcage(profile)
    clavicles = build_clavicles()
    curves_to_mesh(ribs + cartilage + clavicles)
    bpy.data.objects.remove(profile, do_unlink=True)
    for c in ribs + clavicles:
        zone_material(c, BONE, "CorticalBone")
    for c in cartilage:
        zone_material(c, CARTILAGE, "CostalCartilage")

    obj = join_all([solid, discs, joints] + ribs + cartilage + clavicles, "Skeleton")
    print(f"[{TAG}] joined: {tri_count(obj)} triangles")
    enforce_budget(obj, TRI_BUDGET, TAG)
    smooth(obj, 52.0)
    bake_zone_colors(obj, TAG, roughness=0.62)
    scale_to_scene(obj)
    export(obj, "skeleton.glb", TAG)


if __name__ == "__main__":
    main()
