# immune.py — IMMUNE / LYMPHATIC system for the anatomy page.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/immune.py
# Look: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/preview.py \
#         -- assets/organs/immune.glb /tmp/immune.png 3
#
# WHAT THIS REPLACES: a stack of flattened tori ("ribcage lattice") that had nothing to do
# with the lymphatic system.
#
# THE FIVE RECOGNITION FEATURES (ANATOMY-REFERENCE.md section 10):
#   1. green — the one colour convention that says "lymph"
#   2. bead-chain node clusters at neck, armpits, mediastinum, mesentery, groin
#   3. spleen — a fist-sized NOTCHED bean high in the LEFT flank, hilum facing antero-medially
#   4. one thin midline duct (thoracic duct) climbing the spine to the left collarbone
#   5. thymus — a bilobed pink-grey shield behind the sternum, points down, above the heart
#
# All coordinates are body frame (x = anatomical LEFT, y = superior, z = anterior, cm) and go
# through organkit.B(). No randomness anywhere: the "scatter" in each node cluster is a fixed
# table of offsets, not a PRNG.
import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector, Matrix  # noqa: E402
import organkit as K  # noqa: E402

TRI_BUDGET = 4400

C_SPLEEN = "#5E2A38"   # spleen is conventionally darker and purpler than the liver
C_THYMUS = "#C79AA0"
C_NODE = "#5F8F6A"
C_VESSEL = "#7FA98A"


# ------------------------------------------------------------------------------------- spleen

SPLEEN_STATIONS = 22
SPLEEN_SIDES = 18
NOTCH_AT = (-2.9, -0.3, 2.3)      # the classic 2-3 notches on the ANTERIOR border
NOTCH_SIDE = -1.0                 # which border carries them (+1 posterior, -1 anterior)


def build_spleen():
    """12 x 7 x 4 cm at (+11, -19, -6), long axis along rib 10 (upper end postero-medial,
    lower end antero-lateral).

    Built as a loft rather than a deformed sphere because the two features that name a spleen
    both live in the cross-section: a strongly CONVEX diaphragmatic face against the ribs, and
    a flattened/grooved HILAR face opposite it — plus the notched anterior border. A loft lets
    the radius be a function of (station, angle), so all three are exact.

    Local frame: +x = long axis, +z = hilum (medial), +y = anterior border.
    """
    half = 6.0
    path = [Vector((-half + 2 * half * i / (SPLEEN_STATIONS - 1), 0.0, 0.0))
            for i in range(SPLEEN_STATIONS)]

    def taper(u):
        # blunt ends, fattest just below the middle — an orange-segment, not a rugby ball
        s = u / (half * 1.045)
        return math.sqrt(max(0.0, 1.0 - s * s)) ** 0.62 * (1.0 + 0.05 * s)

    radii = [taper(p.x) for p in path]
    # round the two poles off hard — a loft cap left at full radius renders as a flat disc,
    # which is what the first spleen render showed at its lower end
    for i, f in ((0, 0.20), (1, 0.62), (-2, 0.62), (-1, 0.20)):
        radii[i] *= f

    def bump(i, k, r):
        a = 2.0 * math.pi * k / SPLEEN_SIDES
        u = path[i].x
        # angle measured from the hilar face (a = 0 -> +z -> medial)
        d_hilum = min(abs(a), abs(a - 2.0 * math.pi))
        # flatten the whole medial face, then cut a deep hilar groove down its middle
        r *= 1.0 - 0.20 * math.exp(-(d_hilum / 1.15) ** 2)
        r *= 1.0 - 0.34 * math.exp(-(d_hilum / 0.42) ** 2) * math.exp(-(u / 4.2) ** 2)
        # notches: V-cuts in the anterior border, the spleen's signature
        border = math.pi * 0.5 * NOTCH_SIDE % (2.0 * math.pi)
        d_border = min(abs(a - border), 2.0 * math.pi - abs(a - border))
        for u0 in NOTCH_AT:
            r *= 1.0 - 0.30 * math.exp(-(d_border / 0.50) ** 2) * math.exp(-((u - u0) / 0.85) ** 2)
        return r

    obj = K.loft("Spleen", path, radii, sides=SPLEEN_SIDES, profile=(2.05, 3.55),
                 up=Vector((0.0, 0.0, 1.0)), bump=bump)
    rot = K.basis(K.B(6.0, -10.0, 6.0),          # upper postero-medial -> lower antero-lateral
                  K.B(-0.88, 0.05, 0.47))        # hilum looks antero-medially, at the stomach
    K.place(obj, rot=rot, offset=K.B(11.0, -19.0, -6.0))
    return K.paint(obj, C_SPLEEN)


# ------------------------------------------------------------------------------------- thymus

def build_thymus():
    """Two flat teardrop lobes fused at the midline, points DOWN, draped behind the top of the
    sternum over the great vessels: 5 wide x 4 tall x 1.5 thick at (0, -5, +5).

    Metaballs, because the two lobes have to be one continuous bilobed shield with a cleft at
    the bottom — two separate ellipsoids read as two random blobs, which is exactly what the
    first render showed. Radii stay tight and stiffness high so the cleft survives the fusion
    (BUILD-NOTES 12.11, trap 4).
    """
    els = []
    # each lobe: a vertical run tapering to an inferior point
    for side in (-1.0, 1.0):
        for y, r in ((-3.10, 1.50), (-4.05, 1.52), (-5.00, 1.34),
                     (-5.85, 1.02), (-6.55, 0.70), (-7.05, 0.40)):
            lean = side * (1.30 + 0.10 * (y + 5.0))    # lobes splay slightly at the top
            els.append((K.B(lean, y, 5.0), r, 2.8))
    # the isthmus of tissue that joins them across the midline, high up
    for y, r in ((-3.35, 1.05), (-4.20, 0.86)):
        els.append((K.B(0.0, y, 5.0), r, 2.6))
    obj = K.metaballs("Thymus", els, resolution=0.32, render_resolution=0.34)
    # flatten front-to-back: the thymus is a 1.5 cm-thick sheet, not a pair of sausages
    K.place(obj, scale=(1.0, 0.40, 1.0))
    K.place(obj, offset=K.B(0.0, 0.0, 5.0 * 0.60))     # keep it at z = +5 after the flatten
    return [K.paint(obj, C_THYMUS)]


# -------------------------------------------------------------------------------------- nodes

# Fixed offset tables — a cluster has to look like a bunch of grapes, and this is how it does
# that without touching `random` (BUILD-NOTES 12.7).
_SPRAY_5 = [(0.0, 0.0, 0.0), (1.15, 1.35, 0.55), (-0.95, 1.05, -0.7),
            (0.9, -1.45, -0.5), (-1.1, -1.2, 0.8)]
_SPRAY_8 = _SPRAY_5 + [(0.15, 2.4, 0.95), (2.1, 0.2, -0.9), (-1.9, -0.3, 1.0)]


def _chain(base, step, n):
    return [(base[0] + step[0] * i, base[1] + step[1] * i, base[2] + step[2] * i)
            for i in range(n)]


def node_sites():
    sites = []
    # cervical — a chain down each side of the neck, the cluster everyone has felt
    for side in (-1.0, 1.0):
        sites += _chain((side * 3.6, 8.2, 0.9), (side * -0.16, -2.35, 0.3), 4)
    # axillary — the armpit bunch
    for side in (-1.0, 1.0):
        sites += [(side * 16.0 + side * abs(o[0]) * 0.9, -7.0 + o[1], o[2] * 1.1)
                  for o in _SPRAY_5]
    # mediastinal — around the trachea, above the heart
    sites += [(o[0] * 1.05, -6.0 + o[1] * 1.1, -4.0 + o[2] * 0.9) for o in _SPRAY_5]
    # mesenteric — sprinkled through the gut region
    sites += [(o[0] * 3.3, -32.0 + o[1] * 2.1, 2.0 + o[2] * 1.4) for o in _SPRAY_8]
    # inguinal — along each groin crease
    for side in (-1.0, 1.0):
        sites += _chain((side * 9.6, -46.8, 4.2), (side * -1.15, -0.95, 0.35), 4)
    return sites


def build_nodes():
    parts = []
    for i, p in enumerate(node_sites()):
        # deterministic per-node tilt so the beans do not all point the same way
        ang = (i * 0.7391) % (2.0 * math.pi)
        rot = Matrix.Rotation(ang, 3, "Z") @ Matrix.Rotation(0.42 * math.cos(i * 1.3), 3, "X")
        parts.append(K.bean(f"Node{i:02d}", K.B(*p), (0.50, 0.82, 0.50), rot=rot))
    for p in parts:
        K.paint(p, C_NODE)
    return parts


# ------------------------------------------------------------------------------------ vessels

# The tributary web. Thin, green, and converging upward on the two venous angles at the
# collarbones — that convergence is what makes it read as lymphatic drainage rather than
# blood vessels.
LEFT_ANGLE = (4.0, 0.5, -2.0)
RIGHT_ANGLE = (-4.0, 0.5, -2.0)
CISTERNA = (1.0, -31.0, -8.0)

VESSELS = [
    # thoracic duct — the one thin midline tube climbing the spine to the LEFT collarbone
    ([CISTERNA, (1.0, -26.0, -8.5), (0.6, -18.0, -8.6), (0.8, -10.0, -8.0),
      (1.6, -4.0, -7.0), (3.0, -1.0, -4.6), LEFT_ANGLE], 0.34),
    # right lymphatic duct — short, drains the right head/arm quadrant only
    ([(-3.2, -4.5, -4.2), (-3.8, -2.0, -3.0), RIGHT_ANGLE], 0.26),
]
for _s, _angle in ((1.0, LEFT_ANGLE), (-1.0, RIGHT_ANGLE)):
    VESSELS += [
        # cervical chain vessel and its drainage into the venous angle
        ([(_s * 3.1, 1.2, 1.8), (_s * 3.5, 4.2, 1.5), (_s * 3.6, 8.2, 0.9)], 0.20),
        ([(_s * 3.1, 1.2, 1.8), (_s * 3.7, 0.7, -0.4), _angle], 0.20),
        # axillary -> mediastinum
        ([(_s * 15.4, -7.0, 0.2), (_s * 10.0, -6.6, -1.8), (_s * 4.0, -6.2, -3.4),
          (_s * 1.4, -6.0, -4.0)], 0.20),
        # inguinal -> iliac -> cisterna chyli
        ([(_s * 9.4, -47.4, 4.4), (_s * 5.6, -42.0, 1.2), (_s * 2.8, -36.0, -2.2),
          (_s * 1.4, -32.5, -5.2), CISTERNA], 0.22),
    ]
VESSELS += [
    # mediastinum down onto the duct
    ([(0.0, -6.4, -4.2), (0.8, -7.6, -6.4), (0.9, -9.0, -8.0)], 0.20),
    # mesenteric bunch -> cisterna
    ([(0.0, -32.6, 1.6), (0.6, -31.8, -2.2), CISTERNA], 0.20),
    # splenic lymphatics: spleen hilum -> cisterna (ties the spleen into the network)
    ([(9.6, -19.6, -5.2), (5.0, -22.0, -6.6), (1.6, -26.0, -7.6), (1.0, -30.0, -8.0)], 0.20),
    # thymus -> left venous angle
    ([(1.0, -4.2, 4.6), (2.6, -2.0, 1.0), LEFT_ANGLE], 0.18),
]


def build_vessels():
    parts = []
    for i, (path, radius) in enumerate(VESSELS):
        obj = K.loft(f"Lymphatic{i:02d}", K.Bpath(path), radius, sides=6)
        parts.append(K.paint(obj, C_VESSEL))
    return parts


def main():
    K.clear_scene()
    groups = {"spleen": [build_spleen()], "thymus": build_thymus(),
              "nodes": build_nodes(), "vessels": build_vessels()}
    parts = []
    for name, g in groups.items():
        print(f"[immune] {name}: {len(g)} objects, {sum(K.tri_count(o) for o in g)} triangles")
        parts += g
    obj = K.join(parts, "Immune")
    K.finish(obj, TRI_BUDGET, "immune", label="immune")
    K.export(obj, "immune", label="immune")


if __name__ == "__main__":
    main()
