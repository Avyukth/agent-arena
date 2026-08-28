# endocrine.py — ENDOCRINE system for the anatomy page.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/endocrine.py
# Look: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/lookat.py \
#         -- assets/organs/endocrine.glb .anat-preview/endocrine.png 3 --focus=0,2.5,3.5,6
#
# WHAT THIS REPLACES: seven identical icosahedra in a vertical line.
#
# The glands are small; their SCATTERED-YET-SPECIFIC PLACEMENT is the recognition cue
# (ANATOMY-REFERENCE.md section 13):
#   1. thyroid butterfly hugging the windpipe — two lobes + an isthmus crossing the front
#   2. adrenal hats on the kidneys — right a pyramid, left a crescent, both at z = -8
#   3. pancreas tadpole lying across the upper abdomen, head in the duodenal C, tail at the
#      spleen
#   4. pituitary pea dangling under the middle of the skull on its stalk
#   5. all strung near the midline vertical axis
#
# Body frame throughout (x = anatomical LEFT, y = superior, z = anterior, cm) via organkit.B().
import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402
import organkit as K  # noqa: E402

TRI_BUDGET = 2800

C_THYROID = "#B0524B"
C_PARATHYROID = "#D2A05F"
C_ADRENAL = "#DFA54C"     # conventionally yellowish — they are fatty
C_PANCREAS = "#E3C28D"
C_PITUITARY = "#C06858"


# ------------------------------------------------------------------------------------ thyroid

TRACHEA_Z = 3.8           # the windpipe the gland is wrapped around, at x = 0


def build_thyroid():
    """Butterfly / H at (0, +2.5, +3.5): two lobes 5 x 2.5 x 2 cm flanking the trachea at
    (+-2.5, +2.5, +3.5), joined by a 1.5 cm isthmus band crossing the front of the trachea,
    each lobe wrapping ~120 degrees backward around it and tapering to a pointed upper pole.

    Metaballs: the isthmus has to be continuous with both lobes or the gland reads as three
    separate lumps rather than one butterfly. Radii stay small relative to the 5 cm lobe
    spacing so the two lobes do not merge into a single mass (BUILD-NOTES 12.11, trap 4).
    """
    # Blender metaball sizing, so the numbers below are anatomy and not guesses: an element
    # of influence radius R and stiffness s meets the default threshold T = 0.6 at
    #     r_surface = R * sqrt(1 - sqrt(T / s))
    # which at s = 2.6 is 0.721 R. The first pass used R ~= 0.9 and got a string of separate
    # beads: r_surface was 0.65 against a 1.1 cm element spacing, so nothing fused and each
    # lobe came out half its 2.5 cm width. Everything here is sized through that formula.
    els = []
    for side in (-1.0, 1.0):
        # main body of the lobe, hugging the flank of the trachea. R 1.75 -> 1.26 cm half
        # width, i.e. the reference's 2.5 cm lobe.
        for y, r in ((0.90, 1.55), (1.90, 1.75), (2.90, 1.75), (3.80, 1.55)):
            els.append((K.B(side * 2.45, y, TRACHEA_Z + 0.1), r, 2.6))
        # superior pole: tapers to a point, the tell that separates thyroid from "two blobs"
        els.append((K.B(side * 2.05, 4.60, TRACHEA_Z + 0.3), 1.15, 2.6))
        els.append((K.B(side * 1.75, 5.25, TRACHEA_Z + 0.4), 0.72, 2.6))
        # posterior horn: the wrap backward around the windpipe
        for y in (2.00, 3.00):
            els.append((K.B(side * 2.20, y, TRACHEA_Z - 1.30), 1.15, 2.6))
    # isthmus: a 1.5 cm band across the FRONT of the trachea joining the two lobes. It has to
    # reach x = +-1.19 (the lobes' inner edge) to fuse; R 1.05 at x = +-0.95 reaches 1.71.
    for x, r in ((-1.40, 0.92), (-0.80, 1.02), (0.0, 1.08), (0.80, 1.02), (1.40, 0.92)):
        els.append((K.B(x, 2.15, TRACHEA_Z + 0.70), r, 2.6))
    obj = K.metaballs("Thyroid", els, resolution=0.38, render_resolution=0.40)
    return [K.paint(obj, C_THYROID)]


def build_parathyroids():
    """Four rice grains on the back faces of the thyroid lobes."""
    parts = []
    for side in (-1.0, 1.0):
        for y in (1.35, 3.55):
            g = K.ellipsoid(f"Parathyroid{'L' if side > 0 else 'R'}{int(y * 10)}",
                            K.B(side * 2.25, y, TRACHEA_Z - 1.5), (0.26, 0.36, 0.22), subdiv=1)
            parts.append(K.paint(g, C_PARATHYROID))
    return parts


# ----------------------------------------------------------------------------------- adrenals

def build_adrenals():
    """Caps perched ON TOP of each kidney's upper pole, at z = -8 with the kidneys
    (kidney L centre (+5.5,-26,-8), kidney R (-5.5,-28,-8) — the right one sits lower because
    the liver pushes it down, so its adrenal does too).

    Right = pyramid/hat; left = crescent draped over the pole. Different shapes on purpose:
    that asymmetry is real and it stops them reading as "two identical beads".
    """
    parts = []

    # RIGHT — pyramid, apex up, 6 sides so the facets read as a pyramid rather than a cone
    right = K.loft("AdrenalR",
                   K.Bpath([(-5.25, -24.35, -8.20), (-5.15, -23.45, -8.05),
                            (-5.00, -22.55, -7.95), (-4.85, -21.65, -7.85)]),
                   [1.85, 1.58, 1.02, 0.26], sides=7, profile=(1.0, 0.84),
                   up=K.B(0.0, 0.0, 1.0))
    parts.append(K.paint(right, C_ADRENAL))

    # LEFT — crescent, straddling the upper pole of the left kidney
    left = K.loft("AdrenalL",
                  K.Bpath([(3.05, -22.85, -8.55), (3.95, -21.45, -8.30),
                           (5.35, -20.85, -8.10), (6.75, -21.55, -7.95),
                           (7.35, -22.75, -7.90)]),
                  [0.26, 0.98, 1.08, 0.86, 0.24], sides=8, profile=(1.0, 0.82),
                  up=K.B(0.0, 0.0, 1.0))
    parts.append(K.paint(left, C_ADRENAL))
    return parts


# ----------------------------------------------------------------------------------- pancreas

PANCREAS_SIDES = 10
PANCREAS_SEG = 4

# head nested in the duodenal C at (-4,-27,-3), body crossing the midline in front of the
# spine, tail tipping up-left to touch the spleen hilum at (+10,-22,-5)
# The tadpole's BODY and TAIL are a loft; the bulbous HEAD is a separate mass tucked into the
# duodenal C, because the head is 5 cm across but only ~2 cm long along the organ's axis — as a
# loft station it came out a squat disc with a sliced-off face, which is what the first render
# showed. Modelling it as its own rounded mass that the loft runs into is both truer and
# cheaper. Head (-4,-27,-3), tail up-left to the spleen hilum (+10,-22,-5).
PANCREAS_CTRL = [(-4.85, -27.35, -3.05), (-2.60, -26.70, -3.30), (-1.10, -26.25, -3.60),
                 (1.70, -25.25, -4.05), (4.60, -24.25, -4.45), (7.30, -23.20, -4.80),
                 (9.90, -22.10, -5.05)]
PANCREAS_R = [1.30, 1.16, 1.02, 1.28, 1.22, 0.90, 0.24]


def build_pancreas():
    """Tadpole / flattened fish, 15 cm long, 3-4 cm tall, 2 cm thick, retroperitoneal at
    z ~ -4, tilted up ~15 degrees toward the left. Profile (1.5, 0.85) is what flattens it:
    a round tube here would read -r as a length of bowel. Note the NECK — the waist between head
    and body — which is what makes the outline a tadpole rather than a sausage."""
    path = K.catmull(K.Bpath(PANCREAS_CTRL), PANCREAS_SEG)
    radii = K.resample_radii(PANCREAS_R, PANCREAS_SEG)
    radii[-1] *= 0.45

    def bump(i, k, r):
        # lobulation: the pancreas surface is visibly lumpy, unlike the smooth gut beside it.
        # Two out-of-phase sinusoids, deterministic, amplitude ~5% (guide pitfall 16).
        a = 2.0 * math.pi * k / PANCREAS_SIDES
        return r * (1.0 + 0.052 * math.sin(i * 1.55) * math.cos(a * 2.0)
                    + 0.034 * math.sin(i * 0.83 + a * 3.0))

    body = K.loft("Pancreas", path, radii, sides=PANCREAS_SIDES, profile=(1.50, 0.85),
                  up=K.B(0.0, 1.0, 0.0), bump=bump)

    def lumpy(c):
        # same lobulation on the head so the two masses read as one organ
        r = c.length or 1.0
        return c * (1.0 + 0.05 * math.sin(c.x * 2.3) * math.cos(c.z * 2.1))

    head = K.ellipsoid("PancreasHead", K.B(-4.55, -27.45, -3.05), (2.25, 1.42, 2.45),
                       subdiv=2, deform=lumpy)
    # uncinate process: the hook of head tissue that tucks left-and-down behind the vessels
    unc = K.ellipsoid("Uncinate", K.B(-3.10, -29.15, -3.50), (1.30, 0.72, 0.98), subdiv=2)
    return [K.paint(o, C_PANCREAS) for o in (body, head, unc)]


# ---------------------------------------------------------------------- pituitary and pineal

def build_pituitary():
    """A 1.2 x 1.0 x 0.6 cm pea hanging by a 0.5 cm stalk under the middle of the skull.
    Tiny, but 'dangling on a stalk mid-skull' is the whole recognition cue."""
    parts = []
    gland = K.ellipsoid("Pituitary", K.B(0.0, 19.0, 1.0), (0.60, 0.50, 0.32), subdiv=2)
    parts.append(K.paint(gland, C_PITUITARY))
    stalk = K.loft("Infundibulum",
                   K.Bpath([(0.0, 20.85, 1.05), (0.0, 20.15, 1.02), (0.0, 19.55, 1.0)]),
                   [0.17, 0.19, 0.26], sides=6, up=K.B(0.0, 0.0, 1.0))
    parts.append(K.paint(stalk, C_PITUITARY))
    # pineal — an 0.8 cm grain further back, keeps the "strung along the midline" reading
    pineal = K.ellipsoid("Pineal", K.B(0.0, 21.0, -3.0), (0.34, 0.42, 0.30), subdiv=1)
    parts.append(K.paint(pineal, C_PITUITARY))
    return parts


def main():
    K.clear_scene()
    groups = {
        "thyroid": build_thyroid(),
        "parathyroids": build_parathyroids(),
        "adrenals": build_adrenals(),
        "pancreas": build_pancreas(),
        "pituitary": build_pituitary(),
    }
    parts = []
    for name, g in groups.items():
        print(f"[endocrine] {name}: {len(g)} objects, "
              f"{sum(K.tri_count(o) for o in g)} triangles")
        parts += g
    obj = K.join(parts, "Endocrine")
    K.finish(obj, TRI_BUDGET, "endocrine", label="endocrine")
    K.export(obj, "endocrine", label="endocrine")


if __name__ == "__main__":
    main()
