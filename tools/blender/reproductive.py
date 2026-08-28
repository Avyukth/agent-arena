# reproductive.py — REPRODUCTIVE system for the anatomy page.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/reproductive.py
# Look: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/lookat.py \
#         -- assets/organs/reproductive.glb .anat-preview/repro.png 3 --focus=0,-45,-1,16
#
# BRIEF: anatomically neutral and tasteful — the PELVIC BOWL with paired gonadal structures
# suggested. Restraint is correct here; this organ is the page's metaphor for subagent
# spawning, not a medical plate. So the recognisable object is the PELVIS, which everyone can
# name on sight, and the reproductive content is a restrained neutral set inside it:
#
#   1. the pelvic bowl — flaring iliac wings, a sacral wedge at the back, and the ring of the
#      pelvic brim closing at the pubic symphysis in front
#   2. paired almond gonads at (+-6, -44, -1), with short ducts arching to the midline
#   3. one small neutral midline body inside the bowl
#   4. the bladder in FRONT of it, which is what fixes the anterior direction for a viewer
#
# Sizes and positions from ANATOMY-REFERENCE.md sections 7 and 12; body frame throughout
# (x = anatomical LEFT, y = superior, z = anterior, cm) via organkit.B().
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402
import organkit as K  # noqa: E402

TRI_BUDGET = 2900

# PALETTE — Anatomy Atelier register: muted, desaturated, cream-and-rose rather than raw meat.
C_BONE = "#E6DCC6"        # bone ivory, the convention; joint recesses darken via shade_cavity
C_GONAD = "#E0A8A0"
C_GONAD_HILUM = "#BE8582"  # the medial face where the duct and vessels enter — a second zone
C_DUCT = "#CE8C8A"
C_MIDLINE = "#C47279"
C_BLADDER = "#E7D9A6"
C_TRUNK = "#9B93B8"       # iliac vessels — pale blue-grey, the great-vessel family
C_BRANCH = "#6B3A4E"      # smaller surface vessels — deep maroon-purple


# --------------------------------------------------------------------------------- the bowl

# The pelvic brim, anticlockwise from the sacral promontory. This ring is the bowl's rim and
# it is also what sets the pelvic inlet's forward tilt: the promontory sits high and back at
# z = -7.5, the pubic symphysis low and forward at (0, -50, +4).
BRIM = [(0.0, -40.5, -7.5), (5.5, -42.0, -6.5), (8.2, -45.4, -1.0), (6.6, -50.4, -0.8),
        (4.2, -50.8, 2.6), (0.0, -50.2, 4.2), (-4.2, -50.8, 2.6), (-6.6, -50.4, -0.8),
        (-8.2, -45.4, -1.0), (-5.5, -42.0, -6.5)]
# The ring's calibre carries the hip anatomy: it swells at the ACETABULUM where the blade
# meets it, stays heavy through the ISCHIAL TUBEROSITY (the sit-bone), and thins to the pubic
# rami and symphysis. An earlier pass hung these on as separate bosses and they rendered as
# loose eggs stuck to a hoop; as a varying loft radius they are one continuous bone.
BRIM_R = [1.10, 1.48, 1.85, 1.62, 1.15, 1.22, 1.15, 1.62, 1.85, 1.48]


def build_brim():
    path = K.catmull_closed(K.Bpath(BRIM), 3)
    radii = K.resample_radii_closed(BRIM_R, 3)
    obj = K.loft("PelvicBrim", path, radii, sides=9, closed=True)
    K.paint(obj, C_BONE)
    # bone is one hue, but a skeleton reads as bone because the recesses around each joint are
    # darker and warmer than the shafts — that value break is the whole cue
    K.shade_cavity(obj, strength=0.34)
    return [obj]


def build_sacrum():
    """The wedge at the back of the bowl: wide at the promontory, tapering to the coccyx.
    Without it the ring reads as a hoop rather than a basin."""
    obj = K.loft("Sacrum",
                 K.Bpath([(0.0, -39.6, -7.8), (0.0, -42.6, -8.4), (0.0, -45.6, -8.0),
                          (0.0, -48.2, -6.8), (0.0, -50.2, -5.4)]),
                 [2.90, 2.60, 2.10, 1.40, 0.70], sides=7, profile=(0.38, 1.75),
                 up=K.B(0.0, 0.0, 1.0))
    return [K.paint(obj, C_BONE)]


def _wing_surface(side):
    """Iliac wing as a curved plate: a crest arc (PSIS -> the high point of the crest -> ASIS)
    lofted down to the brim, bulging laterally in the middle. That bulge is the gluteal
    convexity, and its inside is the iliac fossa — the two faces of one blade."""
    # crest: PSIS beside the sacrum -> the high point of the iliac crest at (+-14,-40,-2) ->
    # ASIS out in front. rim: the blade's lower edge, following the brim round to the hip.
    crest = ((side * 3.6, -40.2, -8.4), (side * 13.8, -38.6, -2.4), (side * 12.4, -42.6, 4.2))
    rim = ((side * 5.2, -42.2, -6.6), (side * 8.6, -45.2, -1.0), (side * 7.0, -47.4, 2.6))

    def fn(u, v):
        a = K.bezier2(*crest, u)
        b = K.bezier2(*rim, u)
        # the greater sciatic notch: near the posterior border the blade does not reach the
        # rim at all, it is cut away. That deep concavity is most of what distinguishes an
        # ilium from a fin, and the first render had a straight cut there instead.
        import math as _m
        v0 = 0.50 * _m.exp(-((u - 0.10) / 0.20) ** 2)
        p = b.lerp(a, v0 + (1.0 - v0) * v)
        # lateral flare, strongest mid-blade: convex outside (gluteal), concave inside (the
        # iliac fossa) — the two faces of one blade
        flare = 2.35 * (v ** 0.60) * (1.0 - 0.42 * v) * (0.30 + 0.70 * (1.0 - abs(2 * u - 1)))
        curl = 1.15 * v * max(0.0, u - 0.50)
        return K.B(p.x + side * flare, p.y, p.z + curl)

    return fn


def build_wings():
    parts = []
    for side in (-1.0, 1.0):
        w = K.grid_surface(f"Ilium{'L' if side > 0 else 'R'}", 11, 5,
                           _wing_surface(side), thickness=0.55)
        K.paint(w, C_BONE)
        K.shade_cavity(w, strength=0.36)     # the iliac fossa reads concave, the gluteal face convex
        parts.append(w)
    return parts


# The iliac vessels crossing the pelvic brim, and the gonadal vessels descending to each gonad.
# Vessels running over the bone are what stops the bowl reading as a moulded plastic ring — and
# the iliacs genuinely follow the brim, so this is anatomy rather than decoration.
def build_pelvic_vessels():
    parts = []
    for side in (-1.0, 1.0):
        tag = "L" if side > 0 else "R"
        iliac = K.loft(f"Iliac{tag}",
                       K.catmull(K.Bpath([(side * 1.80, -39.90, -7.30),
                                          (side * 4.20, -42.00, -5.60),
                                          (side * 6.40, -44.60, -1.60),
                                          (side * 6.60, -47.00, 1.00)]), 2),
                       K.resample_radii([0.45, 0.40, 0.34, 0.28], 2), sides=6,
                       up=K.B(0.0, 0.0, 1.0))
        parts.append(K.paint(iliac, C_TRUNK))
        internal = K.loft(f"IliacInternal{tag}",
                          K.catmull(K.Bpath([(side * 5.20, -43.20, -4.20),
                                             (side * 6.00, -46.00, -4.00),
                                             (side * 6.20, -48.60, -2.60)]), 2),
                          K.resample_radii([0.26, 0.21, 0.15], 2), sides=5,
                          up=K.B(0.0, 0.0, 1.0))
        parts.append(K.paint(internal, C_BRANCH))
        gonadal = K.loft(f"Gonadal{tag}",
                         K.catmull(K.Bpath([(side * 2.60, -38.60, -6.60),
                                            (side * 4.20, -40.80, -4.40),
                                            (side * 5.40, -42.60, -2.20),
                                            (side * 5.90, -43.60, -1.40)]), 2),
                         K.resample_radii([0.20, 0.18, 0.15, 0.12], 2), sides=5,
                         up=K.B(0.0, 0.0, 1.0))
        parts.append(K.paint(gonadal, C_BRANCH))
    return parts


# ------------------------------------------------------------------------ the neutral set

def build_gonads():
    """Paired almond ellipsoids, 3.5 x 2 x 1 cm at (+-6, -44, -1), each with a short duct
    arching medially. Paired-and-symmetric is the whole reading; nothing more is needed."""
    parts = []
    for side in (-1.0, 1.0):
        tag = "L" if side > 0 else "R"
        g = K.ellipsoid(f"Gonad{tag}", K.B(side * 6.0, -44.0, -1.0),
                        (1.05, 1.75, 0.55), subdiv=3)
        # second zone: the medial face, where the duct and the gonadal vessels arrive, is
        # darker than the free surface — the same hilum logic as the spleen and the kidneys
        pale, hil = K.hex_linear(C_GONAD), K.hex_linear(C_GONAD_HILUM)
        centre_x = side * 6.0

        def medial(co, _cx=centre_x, _s=side):
            t = max(0.0, min(1.0, -_s * (co.x - _cx) / 1.05))
            return K.lerp_rgb(pale, hil, t * t)

        K.paint_fn(g, medial)
        parts.append(g)
        duct = K.loft(f"Duct{tag}",
                      K.catmull(K.Bpath([(side * 5.6, -42.6, -1.0), (side * 4.4, -41.9, -0.4),
                                         (side * 2.4, -42.4, 0.1), (side * 0.9, -44.0, 0.2)]),
                                2),
                      K.resample_radii([0.30, 0.26, 0.24, 0.28], 2), sides=6,
                      up=K.B(0.0, 0.0, 1.0))
        parts.append(K.paint(duct, C_DUCT))
    return parts


def build_midline():
    """One small neutral body on the midline inside the bowl, tilted forward over the
    bladder. Deliberately generic: enough to complete the set, not a diagram of either
    variant."""
    obj = K.ellipsoid("MidlineBody", K.B(0.0, -45.4, 0.1), (1.75, 2.25, 1.05), subdiv=2,
                      deform=lambda c: Vector((c.x * (0.55 + 0.45 * (c.y + 2.25) / 4.5),
                                               c.y,
                                               c.z * (0.60 + 0.40 * (c.y + 2.25) / 4.5))))
    return [K.paint(obj, C_MIDLINE)]


def build_bladder():
    """Context, shared with the kidneys' ureters: a 6 cm sac at (0, -48, +3), in FRONT of
    everything else in the bowl. It is what tells a viewer which way the pelvis is facing."""
    obj = K.ellipsoid("Bladder", K.B(0.0, -47.9, 3.1), (2.55, 2.25, 2.30), subdiv=2)
    return [K.paint(obj, C_BLADDER)]


def main():
    K.clear_scene()
    groups = {
        "brim": build_brim(),
        "sacrum": build_sacrum(),
        "wings": build_wings(),
        "vessels": build_pelvic_vessels(),
        "gonads": build_gonads(),
        "midline": build_midline(),
        "bladder": build_bladder(),
    }
    parts = []
    for name, g in groups.items():
        print(f"[reproductive] {name}: {len(g)} objects, "
              f"{sum(K.tri_count(o) for o in g)} triangles")
        parts += g
    obj = K.join(parts, "Reproductive")
    K.finish(obj, TRI_BUDGET, "reproductive", label="reproductive")
    K.export(obj, "reproductive", label="reproductive")


if __name__ == "__main__":
    main()
