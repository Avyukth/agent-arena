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

TRI_BUDGET = 5800

# PALETTE — Anatomy Atelier register: muted, desaturated, closer to an illustration plate than
# to raw meat. The reference's hue RELATIONSHIPS are kept (spleen purpler than any liver, lymph
# green) but every value is lifted and greyed off the raw reference hex.
C_SPLEEN = "#8E5B68"        # parenchyma: dusty purple-rose (was #5E2A38, too dark and saturated)
C_SPLEEN_HILUM = "#5C3444"  # the hilar face reads as a second zone, not a shadow
C_THYMUS = "#D3A9AC"
C_NODE = "#6E9A78"
C_VESSEL = "#93BAA0"
C_TRUNK = "#9B93B8"         # splenic artery and vein — pale blue-grey, the great-vessel family
C_BRANCH = "#6B3A4E"        # small surface vessels — deep maroon-purple


# ------------------------------------------------------------------------------------- spleen

SPLEEN_STATIONS = 20
SPLEEN_SIDES = 16
SPLEEN_HALF = 6.0
SPLEEN_PROFILE = (2.05, 3.55)     # (hilum-to-diaphragm half-thickness, border half-width)
NOTCH_AT = (-2.9, -0.3, 2.3)      # the classic 2-3 notches on the ANTERIOR border
NOTCH_SIDE = -1.0                 # which border carries them (+1 posterior, -1 anterior)


def _spleen_taper(u):
    """Blunt ends, fattest just below the middle — an orange-segment, not a rugby ball."""
    s = u / (SPLEEN_HALF * 1.045)
    return math.sqrt(max(0.0, 1.0 - s * s)) ** 0.62 * (1.0 + 0.05 * s)


def _spleen_placement():
    """Rotation and offset taking the spleen's local frame into the body frame. Shared, so the
    surface vessels are built in the SAME local frame and land exactly on the parenchyma."""
    return (K.basis(K.B(6.0, -10.0, 6.0),      # upper postero-medial -> lower antero-lateral
                    K.B(-0.88, 0.05, 0.47)),   # hilum looks antero-medially, at the stomach
            K.B(11.0, -19.0, -6.0))


def spleen_surface(u, a, lift=1.0):
    """A point on the spleen's surface at station `u` (cm along the long axis) and angle `a`
    (0 = the hilar face), in the spleen's LOCAL frame — matching `loft`'s own ring formula,
    offset = nrm*cos(a)*r*p0 + b*sin(a)*r*p1 with nrm = +z and b = -y."""
    r = _spleen_taper(u) * lift
    return Vector((u,
                   -math.sin(a) * r * SPLEEN_PROFILE[1],
                   math.cos(a) * r * SPLEEN_PROFILE[0]))


def build_spleen():
    """12 x 7 x 4 cm at (+11, -19, -6), long axis along rib 10 (upper end postero-medial,
    lower end antero-lateral).

    Built as a loft rather than a deformed sphere because the two features that name a spleen
    both live in the cross-section: a strongly CONVEX diaphragmatic face against the ribs, and
    a flattened/grooved HILAR face opposite it — plus the notched anterior border. A loft lets
    the radius be a function of (station, angle), so all three are exact.

    Local frame: +x = long axis, +z = hilum (medial), +y = anterior border.
    """
    half = SPLEEN_HALF
    path = [Vector((-half + 2 * half * i / (SPLEEN_STATIONS - 1), 0.0, 0.0))
            for i in range(SPLEEN_STATIONS)]
    radii = [_spleen_taper(p.x) for p in path]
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

    # TWO MATERIAL ZONES on one mesh: the convex diaphragmatic parenchyma, and the darker
    # hilar face where the vessels enter. Painted here, in the LOCAL frame, before placement —
    # +z is the hilum by construction, so the zone boundary is exact rather than eyeballed.
    par, hil = K.hex_linear(C_SPLEEN), K.hex_linear(C_SPLEEN_HILUM)

    def zone(co):
        face = max(0.0, min(1.0, co.z / 2.05))       # 0 at the equator, 1 on the hilar face
        along = math.exp(-(co.x / 4.6) ** 2)         # concentrated at the hilum, not the poles
        return K.lerp_rgb(par, hil, face * face * (0.35 + 0.65 * along))

    K.paint_fn(obj, zone)
    K.shade_cavity(obj, strength=0.40)               # deepens the three anterior notches
    rot, offset = _spleen_placement()
    K.place(obj, rot=rot, offset=offset)
    return obj


# The splenic artery reaching the hilum, dividing, and its branches fanning ACROSS the surface.
# Vessels crossing an organ's face are a huge recognition cue — branching tubes say "organ, not
# rock" before the shape has even registered.
#
# Each branch is authored in (station, angle) on the spleen's own surface and lifted 6%, so the
# tube lies PROUD of the parenchyma along its whole length. The first attempt authored them in
# body coordinates and every one of them ended up buried inside the organ, invisible: on a
# curved surface you cannot eyeball an offset in the world frame.
SPLENIC_LIFT = 1.06
SPLENIC_BRANCHES = [
    [(0.2, 0.06), (-1.4, 0.46), (-2.8, 0.88), (-4.1, 1.20)],
    [(0.2, -0.06), (1.7, -0.42), (3.1, -0.82), (4.3, -1.08)],
    [(0.0, 0.10), (0.7, 0.78), (1.0, 1.48), (0.8, 2.05)],
    [(-0.2, -0.10), (-0.7, -0.82), (-1.1, -1.52), (-1.0, -2.10)],
    [(0.1, 0.02), (2.3, 0.58), (3.7, 1.24)],
]
SPLENIC_BRANCH_R = [0.30, 0.23, 0.16, 0.10]


def build_splenic_vessels():
    rot, offset = _spleen_placement()
    parts = []

    # the artery running in along the top of the pancreas tail to the hilum
    hilum = rot @ spleen_surface(0.0, 0.0, SPLENIC_LIFT) + offset
    trunk_ctrl = K.Bpath([(3.4, -22.8, -7.0), (5.6, -21.8, -6.5), (7.4, -20.8, -6.0)])
    trunk = K.loft("SplenicTrunk", K.catmull(trunk_ctrl + [hilum], 2),
                   K.resample_radii([0.30, 0.34, 0.38, 0.36], 2), sides=6)
    parts.append(K.paint(trunk, C_TRUNK))

    for i, ua in enumerate(SPLENIC_BRANCHES):
        pts = [rot @ spleen_surface(u, a, SPLENIC_LIFT) + offset for (u, a) in ua]
        radii = SPLENIC_BRANCH_R[:len(ua)]
        b = K.loft(f"SplenicBranch{i}", K.catmull(pts, 2),
                   K.resample_radii(radii, 2), sides=5)
        parts.append(K.paint(b, C_BRANCH))
    return parts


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
    obj = K.metaballs("Thymus", els, resolution=0.42, render_resolution=0.44)
    # flatten front-to-back: the thymus is a 1.5 cm-thick sheet, not a pair of sausages
    K.place(obj, scale=(1.0, 0.40, 1.0))
    K.place(obj, offset=K.B(0.0, 0.0, 5.0 * 0.60))     # keep it at z = +5 after the flatten
    K.paint(obj, C_THYMUS)
    K.shade_cavity(obj, strength=0.46)                 # the cleft between the lobes reads deep
    return [obj]


# ------------------------------------------------------------------- lymphatic chains + nodes

# A lymphatic chain is a VESSEL and the NODES strung along it — modelling them separately is
# what made the first pass read as a stick figure with joints. Each entry below is one
# drainage route: `ctrl` are control points the loft is smoothed through (so the vessel curves
# instead of running in straight segments), `r` is its calibre at each control point (lymph
# vessels get steadily wider toward their drainage point, ending in a duct), and `nodes` are
# arc-length fractions where a bean sits on the vessel.
#
# Routes are the real ones. The thoracic duct is the recognisable member of the family: it
# begins at the CISTERNA CHYLI around L1-L2, ascends the posterior thorax slightly RIGHT of
# the midline, crosses to the left at about T4-T5, and drains at the LEFT SUBCLAVIAN vein.
# The right lymphatic duct is its much shorter mirror, draining only the right head and arm.

LEFT_ANGLE = (4.2, 0.4, -2.2)          # left venous angle: subclavian meets internal jugular
RIGHT_ANGLE = (-4.2, 0.4, -2.2)
CISTERNA = (0.6, -30.5, -8.6)          # cisterna chyli, L1-L2, in front of the spine

CHAINS = [
    dict(name="ThoracicDuct", sides=7, seg=3,
         ctrl=[CISTERNA, (0.2, -27.0, -8.8), (-0.6, -22.0, -9.0), (-0.9, -16.0, -9.0),
               (-0.6, -10.0, -8.8), (0.6, -6.0, -8.2), (2.2, -3.0, -6.8),
               (3.4, -0.6, -4.6), LEFT_ANGLE],
         r=[0.62, 0.40, 0.34, 0.32, 0.32, 0.34, 0.36, 0.38, 0.44],
         nodes=[]),
    dict(name="RightDuct", sides=6, seg=2,
         ctrl=[(-3.4, -4.2, -4.6), (-3.9, -2.4, -3.6), RIGHT_ANGLE],
         r=[0.22, 0.28, 0.36], nodes=[]),
]

for _s, _angle in ((1.0, LEFT_ANGLE), (-1.0, RIGHT_ANGLE)):
    _side = "L" if _s > 0 else "R"
    CHAINS += [
        # deep cervical chain, running down beside the internal jugular. Long and densely
        # beaded — this is the chain everyone has felt in their own neck.
        dict(name=f"Cervical{_side}", sides=6, seg=2,
             ctrl=[(_s * 3.9, 9.6, 0.2), (_s * 4.1, 6.6, 0.7), (_s * 3.9, 4.0, 0.7),
                   (_s * 3.6, 1.8, 0.0), _angle],
             r=[0.13, 0.17, 0.21, 0.26, 0.33],
             nodes=[0.04, 0.13, 0.22, 0.32, 0.43, 0.54, 0.66, 0.78]),
        # axillary group and the subclavian trunk that carries it to the venous angle
        dict(name=f"Axillary{_side}", sides=6, seg=2,
             ctrl=[(_s * 17.8, -10.2, 1.0), (_s * 16.4, -8.0, 0.6), (_s * 13.6, -5.6, -0.4),
                   (_s * 9.6, -3.6, -1.4), (_s * 6.2, -1.6, -2.0), _angle],
             r=[0.13, 0.19, 0.24, 0.28, 0.31, 0.35],
             nodes=[0.02, 0.09, 0.16, 0.24, 0.33, 0.47]),
        # arm -f tributaries feeding the axilla, so the armpit reads as a drainage basin
        dict(name=f"ArmMed{_side}", sides=5, seg=2,
             ctrl=[(_s * 20.2, -16.4, 2.2), (_s * 19.2, -13.4, 1.7), (_s * 17.8, -10.2, 1.0)],
             r=[0.09, 0.11, 0.14], nodes=[0.14, 0.42]),
        dict(name=f"ArmLat{_side}", sides=5, seg=2,
             ctrl=[(_s * 15.2, -15.0, -0.6), (_s * 16.1, -12.4, -0.1), (_s * 17.2, -10.6, 0.5)],
             r=[0.08, 0.10, 0.13], nodes=[0.20, 0.55]),
        # bronchomediastinal trunk: the nodes around the trachea and carina, dropping onto
        # the thoracic duct
        dict(name=f"Mediastinal{_side}", sides=5, seg=2,
             ctrl=[(_s * 2.8, -3.8, -3.2), (_s * 2.0, -6.2, -4.4), (_s * 1.2, -8.4, -6.6),
                   (_s * 0.3, -10.2, -8.7)],
             r=[0.11, 0.15, 0.18, 0.21],
             nodes=[0.05, 0.20, 0.36, 0.55]),
        # inguinal group, then the iliac and lumbar trunks climbing to the cisterna chyli
        dict(name=f"Inguinal{_side}", sides=6, seg=2,
             ctrl=[(_s * 10.6, -49.6, 5.0), (_s * 8.2, -46.4, 4.0), (_s * 6.2, -42.6, 1.0),
                   (_s * 4.2, -38.0, -3.0), (_s * 2.2, -33.6, -6.6), CISTERNA],
             r=[0.14, 0.20, 0.24, 0.28, 0.32, 0.38],
             nodes=[0.01, 0.06, 0.12, 0.19, 0.28, 0.42, 0.60, 0.78]),
        # a faint tributary running up the thigh into the groin group
        dict(name=f"Leg{_side}", sides=5, seg=2,
             ctrl=[(_s * 7.2, -62.5, 3.0), (_s * 8.9, -56.0, 3.8), (_s * 10.6, -49.6, 5.0)],
             r=[0.09, 0.12, 0.14], nodes=[0.30, 0.68]),
    ]

CHAINS += [
    # intestinal trunks: the mesenteric fan converging on the cisterna chyli
    dict(name="MesentericA", sides=6, seg=2,
         ctrl=[(-4.8, -34.8, 4.6), (-2.8, -33.2, 1.4), (-0.8, -31.6, -4.0), CISTERNA],
         r=[0.12, 0.18, 0.26, 0.34], nodes=[0.03, 0.13, 0.25, 0.40, 0.58]),
    dict(name="MesentericB", sides=6, seg=2,
         ctrl=[(4.4, -33.6, 4.2), (2.6, -32.4, 1.2), (1.0, -31.2, -4.2), CISTERNA],
         r=[0.12, 0.18, 0.26, 0.34], nodes=[0.05, 0.17, 0.30, 0.46]),
    dict(name="MesentericC", sides=6, seg=2,
         ctrl=[(0.2, -37.4, 3.4), (0.3, -34.6, 0.6), (0.5, -32.0, -4.6), CISTERNA],
         r=[0.12, 0.18, 0.26, 0.34], nodes=[0.02, 0.12, 0.24, 0.38, 0.55]),
    # splenic lymphatics, which tie the spleen into the same network
    dict(name="Splenic", sides=6, seg=2,
         ctrl=[(9.6, -19.8, -5.4), (6.2, -22.5, -6.6), (3.0, -26.0, -7.6), (0.9, -29.4, -8.4)],
         r=[0.12, 0.16, 0.20, 0.26], nodes=[0.22, 0.46, 0.70]),
    # thymic drainage into the left venous angle
    dict(name="Thymic", sides=5, seg=2,
         ctrl=[(1.0, -4.6, 4.4), (2.4, -2.6, 1.2), (3.6, -1.0, -1.2), LEFT_ANGLE],
         r=[0.10, 0.14, 0.18, 0.24], nodes=[]),
]

NODE_RADII = (0.50, 0.80, 0.50)      # a 1.6 x 1.0 x 1.0 cm bean; nodes run 0.5-1.5 cm


def _along(tan):
    """Basis whose local +y follows the tangent, so a bean's long axis lies along the vessel."""
    y = Vector(tan).normalized()
    ref = Vector((0.0, 0.0, 1.0))
    if abs(y.dot(ref)) > 0.95:
        ref = Vector((1.0, 0.0, 0.0))
    x = y.cross(ref).normalized()
    z = x.cross(y).normalized()
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))


def _sample(path, t):
    """Position and tangent at fraction t of a station list."""
    f = t * (len(path) - 1)
    i0 = max(0, min(len(path) - 2, int(f)))
    p = path[i0].lerp(path[i0 + 1], f - i0)
    return p, (path[i0 + 1] - path[i0])


def build_chains():
    """One loft per drainage route, with its nodes beaded along it."""
    vessels, nodes = [], []
    for spec in CHAINS:
        path = K.catmull(K.Bpath(spec["ctrl"]), spec["seg"])
        radii = K.resample_radii(spec["r"], spec["seg"])
        vessels.append(K.paint(
            K.loft(spec["name"], path, radii, sides=spec["sides"]), C_VESSEL))
        for j, t in enumerate(spec["nodes"]):
            p, tan = _sample(path, t)
            rot = _along(tan)
            # nudge alternate nodes off the axis: a chain of beads threaded slightly to
            # either side of the vessel reads as tissue, dead-centre reads as a bamboo stalk
            side = rot @ Vector((0.30 * (1 if j % 2 else -1), 0.0, 0.16 * (j % 3 - 1)))
            nodes.append(K.paint(
                K.bean(f"{spec['name']}Node{j}", p + side, NODE_RADII, rot=rot, dent=0.28, u=6, v=3),
                C_NODE))
    return vessels, nodes


def main():
    K.clear_scene()
    vessels, nodes = build_chains()
    groups = {"spleen": [build_spleen()], "splenic": build_splenic_vessels(),
              "thymus": build_thymus(), "nodes": nodes, "vessels": vessels}
    parts = []
    for name, g in groups.items():
        print(f"[immune] {name}: {len(g)} objects, {sum(K.tri_count(o) for o in g)} triangles")
        parts += g
    obj = K.join(parts, "Immune")
    K.finish(obj, TRI_BUDGET, "immune", label="immune")
    K.export(obj, "immune", label="immune")


if __name__ == "__main__":
    main()
