# hands.py — SUPERSEDED. assets/organs/hands.glb now comes from Z-Anatomy via
# tools/blender/recipes/hands.json. Running this file OVERWRITES that asset.
#
# Compared at the same 3,608 triangles. The opposed thumb this file works hard to fake is
# simply true in the Z-Anatomy hand, along with eight individual carpals. Kept for the record.
#
# hands.py — the skeletal upper limb: humerus, paired radius + ulna, and a real hand with a
# carpal cluster, a metacarpal fan, five fingers of correct relative length and an OPPOSED thumb.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/hands.py
# Look: tools/blender/look.sh hands
#
# WHAT MAKES IT READ AS A HAND (ANATOMY-REFERENCE section 8 recognition features):
#   1. five fingers, THREE phalanges each; the thumb has two and is rotated ~45 degrees out of
#      the palm plane so it opposes the others — that rotation is the whole cue.
#   2. TWO forearm bones side by side (ulna thick at the elbow, radius thick at the wrist)
#      against ONE upper-arm bone — the instant "this is an arm, not a stick".
#   3. a ball shoulder joint at the top of the humerus.
#   4. the metacarpal fan spreading through the palm to a knuckle arc.
#   5. the elbow double-bump (the two condyles).
#
# SCALE. The page scales this mesh by TOOL COUNT — roughly 0.4x (Pi, 7 tools) to 2.2x
# (Hermes, 96). At the small end the silhouette is all that survives, so the inter-finger gaps
# are held at >= 1.1 cm at the knuckles and the fingers are splayed rather than parallel: two
# fingers whose gap closes at small scale read as one fat finger. look.py renders a 200 px
# view for exactly this check.
#
# DETERMINISM: no randomness. Every coordinate is authored or derived arithmetically.
import bpy
import bmesh
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bonekit import (BONE, CARTILAGE, RECESS, bake_zone_colors, ball, bone_tube, clear_scene,
                      curves_to_mesh, enforce_budget, export, join_all, scale_to_scene, seg,
                      smooth, tri_count, zone_material, zone_object)

TAG = "hands"
TRI_BUDGET = 7000  # skeleton/limb share of the "remaining systems" pool, BUILD-NOTES 12.5

# Reference section 8 waypoints, arm hanging at the side in the anatomical pose (palm forward).
SHOULDER = (19.0, -1.0, -1.0)
ELBOW = (22.0, -32.0, -2.0)
WRIST = (24.0, -57.4, 0.9)


# --- hand-local frame -------------------------------------------------------------------------
# The hand is authored in (u, v, w): u across the palm toward the THUMB side, v distally down
# the hand, w out of the palm anteriorly. Building it here and mapping once keeps the finger
# maths readable instead of scattering three-axis constants through 20 bone definitions.
HAND_AXIS = (0.9, -17.4, 1.1)   # wrist -> middle fingertip, i.e. the v axis


def _norm(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def hand_frame(side):
    """(origin, u, v, w) for one hand. u points to the thumb side, which is LATERAL — away
    from the midline — because the anatomical pose has the palm facing forward."""
    v = _norm((HAND_AXIS[0] * side, HAND_AXIS[1], HAND_AXIS[2]))
    ref = (side, 0.0, 0.0)
    dot = sum(a * b for a, b in zip(ref, v))
    u = _norm(tuple(ref[k] - dot * v[k] for k in range(3)))
    w = _cross(v, u)                     # palm normal: anterior, palm faces +z
    origin = (WRIST[0] * side, WRIST[1], WRIST[2])
    return origin, u, v, w


def to_body(frame, p):
    o, u, v, w = frame
    return tuple(o[k] + p[0] * u[k] + p[1] * v[k] + p[2] * w[k] for k in range(3))


# --- the arm ------------------------------------------------------------------------------------
def build_arm(bm_cart, side, objs):
    """Every ball here is an ARTICULAR SURFACE and goes into the cartilage zone: the pale
    blue-white against ivory is what turns a row of tubes into a jointed limb."""
    s = side
    bm = bm_cart
    # HUMERUS — one bone: ball head, narrow shaft, flared at the elbow.
    objs.append(bone_tube(f"Humerus_{int(s)}", [
        (s * 18.9, -2.8, -1.1), (s * 19.6, -10.0, -1.4), (s * 20.6, -20.0, -1.7),
        (s * 21.6, -28.0, -1.9), (s * 22.0, -32.2, -2.0),
    ], [1.4, 1.05, 0.98, 1.15, 1.5], sides=12))
    ball(bm, (s * SHOULDER[0], SHOULDER[1], SHOULDER[2]), 2.25, 2)      # humeral head
    ball(bm, (s * 20.5, -32.4, -2.2), 1.55, 2)                          # medial epicondyle
    ball(bm, (s * 23.5, -32.0, -1.7), 1.5, 2)                           # lateral epicondyle

    # FOREARM — TWO bones, ~1.7 cm apart. Ulna is medial (smaller |x|) and thick at the elbow,
    # where its olecranon hooks up behind the joint; radius is lateral, on the thumb side, and
    # thick at the wrist. Seeing two parallel shafts here against one above is the arm cue.
    objs.append(bone_tube(f"Ulna_{int(s)}", [
        (s * 21.0, -30.4, -3.6), (s * 21.3, -33.2, -2.2), (s * 22.0, -42.0, -1.0),
        (s * 22.8, -52.0, 0.0), (s * 23.2, -57.0, 0.5),
    ], [1.2, 1.05, 0.72, 0.6, 0.66], sides=12))
    objs.append(bone_tube(f"Radius_{int(s)}", [
        (s * 23.2, -32.6, -1.2), (s * 23.4, -36.0, -0.9), (s * 24.0, -45.0, 0.1),
        (s * 24.6, -53.0, 0.9), (s * 24.9, -57.2, 1.3),
    ], [0.82, 0.68, 0.72, 0.92, 1.12], sides=12))
    # Distal ends of both forearm -f bones: the wrist joint. Without these the tube end-caps sit
    # in shadow and read as a black gap between the forearm -f and the carpal row.
    ball(bm, (s * 23.2, -57.2, 0.5), 0.78, 1)
    ball(bm, (s * 24.9, -57.4, 1.3), 1.2, 1)


# --- the hand -----------------------------------------------------------------------------------
# 8 carpals in a 4x2 cluster (reference: total 4 x 3 cm), v measured distally from the wrist.
CARPALS = [(-1.65, 1.0, -0.15), (-0.55, 0.9, -0.2), (0.55, 0.95, -0.2), (1.6, 1.15, -0.1),
           (-1.8, 2.5, 0.05), (-0.6, 2.45, -0.05), (0.62, 2.5, -0.05), (1.85, 2.7, 0.15)]

# (name, metacarpal base u, knuckle u, knuckle v, knuckle w, length scale, spread deg)
# Middle finger phalanges are 4.5 : 2.7 : 1.8 cm; index and ring are 90 % of that, little 70 %.
# Knuckle u values span 3.6 .. -3.6, giving the reference's 8.5 cm palm width once bone
# thickness is added, and leaving >= 1.1 cm of air between adjacent fingers. Spreads are small:
# the first iteration fanned them like a bird's foot, which is not what a hand looks like.
FINGERS = [
    ("index",  1.5,  3.6, 10.4, 0.25, 0.90,  4.0),
    ("middle", 0.5,  1.2, 10.9, 0.00, 1.00,  0.5),
    ("ring",  -0.5, -1.3, 10.3, 0.15, 0.90, -3.5),
    ("little", -1.5, -3.6, 9.2, 0.65, 0.70, -8.0),
]
MIDDLE_PHALANGES = (4.5, 2.7, 1.8)
# Each phalanx is (r_base, r_waist, r_head): real finger bones are pinched at the shaft and
# bulged at both ends, and that waist is what stops a row of tubes reading as cutlery.
PHALANX_RADII = [(0.74, 0.58, 0.68), (0.66, 0.52, 0.60), (0.58, 0.46, 0.30)]


def finger_bones(frame, uk, vk, wk, scale, spread_deg):
    """Walk out from a knuckle, adding ~10 degrees of flexion at each joint so the hand has a
    natural curl. Returns [(points, radii), ...] in body coordinates."""
    spread = math.radians(spread_deg)
    p = (uk, vk, wk)
    out = []
    flex = math.radians(9.0)
    for k, base_len in enumerate(MIDDLE_PHALANGES):
        length = base_len * scale
        d = (math.sin(spread) * math.cos(flex), math.cos(spread) * math.cos(flex), math.sin(flex))
        mid = tuple(p[j] + d[j] * length * 0.5 for j in range(3))
        nxt = tuple(p[j] + d[j] * length for j in range(3))
        r = [v * scale ** 0.4 for v in PHALANX_RADII[k]]
        out.append(([to_body(frame, p), to_body(frame, mid), to_body(frame, nxt)], r))
        p = nxt
        flex += math.radians(13.0)     # each joint a little more flexed than the last
    return out


def build_hand(bm_carpal, bm_cart, side, objs):
    frame = hand_frame(side)
    # The carpal cluster is cancellous bone and reads warmer than the cortical shafts around it.
    for c in CARPALS:
        ball(bm_carpal, to_body(frame, c), 0.82, 1)

    for (name, ub, uk, vk, wk, scale, spread) in FINGERS:
        # metacarpal: base packed at the carpal row, waisted shaft, bulged head = the knuckle
        base = (ub, 3.1, -0.1)
        head = (uk, vk, wk)
        mid = tuple((base[j] + head[j]) * 0.5 for j in range(3))
        objs.append(bone_tube(f"MC_{name}_{int(side)}",
                              [to_body(frame, base), to_body(frame, mid), to_body(frame, head)],
                              [0.7, 0.56, 0.8], sides=12))
        # A pale cartilage bead at the knuckle and at each interphalangeal joint. Twenty of
        # these per hand are the equivalent of the reference heart's coronary tree: small,
        # repeating, differently-coloured surface detail is what says "anatomy, not a rock",
        # and here it doubles as the knuckle line the eye looks for.
        ball(bm_cart, to_body(frame, (uk, vk, wk)), 0.92 * scale ** 0.4, 1)
        bones = finger_bones(frame, uk, vk, wk, scale, spread)
        for j, (pts, r) in enumerate(bones):
            objs.append(bone_tube(f"Ph_{name}_{int(side)}", pts, r, sides=12))
            if j < len(bones) - 1:      # a fingertip is not a joint
                ball(bm_cart, pts[-1], r[-1] * 1.28, 0)

    # THUMB. Its metacarpal leaves the trapezium low on the radial side and swings out AND
    # forward out of the palm plane (+w); the two phalanges then angle back MEDIALLY so the tip
    # points across at the other fingers. That return is opposition. The first iteration ran the
    # thumb straight out laterally and it read as a stubby fifth finger, not a thumb.
    # It also has to survive the 0.4x end, where the whole hand is ~45 px: the metacarpal and
    # proximal phalanx are held out at u ~5.3 so the thumb's silhouette clears the index
    # finger, and only the distal phalanx swings back medially.
    thumb = [(1.95, 2.6, -0.4), (3.6, 4.0, 1.4), (5.3, 5.2, 2.9),      # metacarpal
             (5.4, 7.2, 3.9), (5.0, 8.9, 4.3),                          # proximal phalanx
             (4.4, 9.9, 4.2), (3.7, 10.7, 3.9)]                         # distal phalanx
    objs.append(bone_tube(f"MC_thumb_{int(side)}", [to_body(frame, p) for p in thumb[0:3]],
                          [0.92, 0.72, 0.86], sides=12))
    objs.append(bone_tube(f"Ph1_thumb_{int(side)}", [to_body(frame, p) for p in thumb[2:5]],
                          [0.82, 0.66, 0.74], sides=12))
    objs.append(bone_tube(f"Ph2_thumb_{int(side)}", [to_body(frame, p) for p in thumb[4:7]],
                          [0.7, 0.58, 0.34], sides=12))
    ball(bm_cart, to_body(frame, thumb[0]), 0.82, 1)       # carpometacarpal — the saddle joint
    ball(bm_cart, to_body(frame, thumb[2]), 0.88, 1)       # metacarpophalangeal
    ball(bm_cart, to_body(frame, thumb[4]), 0.74, 1)       # interphalangeal


def main():
    clear_scene()
    # THREE MATERIAL ZONES: ivory cortical shafts, pale blue-white articular cartilage at every
    # joint, and warmer cancellous bone in the carpal cluster.
    bm_cart, bm_carpal = bmesh.new(), bmesh.new()
    objs = []
    for side in (-1.0, 1.0):
        build_arm(bm_cart, side, objs)
        build_hand(bm_carpal, bm_cart, side, objs)
    cartilage = zone_object(bm_cart, "ArticularCartilage", CARTILAGE)
    carpals = zone_object(bm_carpal, "Carpals", RECESS)

    # NOTE: no voxel remesh here. It is the obvious way to unify the bones into one shell and
    # it is exactly wrong — any voxel coarse enough to be affordable fuses adjacent fingers
    # into a mitten (BUILD-NOTES 12.11, traps 1 and 4). The bones stay separate closed shells.
    curves_to_mesh(objs)
    for o in objs:
        zone_material(o, BONE, "CorticalBone")
    obj = join_all([cartilage, carpals] + objs, "Hands")
    print(f"[{TAG}] joined: {tri_count(obj)} triangles")
    enforce_budget(obj, TRI_BUDGET, TAG)
    smooth(obj, 52.0)
    bake_zone_colors(obj, TAG, roughness=0.62)
    scale_to_scene(obj)
    export(obj, "hands.glb", TAG)


if __name__ == "__main__":
    main()
