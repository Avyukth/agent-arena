# dna.py — right-handed B-DNA: two antiparallel backbones, major/minor grooves, base-pair rungs.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/dna.py
#
# The grooves are the whole game. Two tubes 180° apart is a fire-escape; B-DNA's strands
# sit ~135° apart so one trench is wide (major) and one is narrow (minor).
#
# Scale is diagrammatic (a teaching model along the spine), proportions are B-form:
#   10.5 bp/turn, right-handed, rise-to-diameter ≈ 3.4 : 2.
#
# DETERMINISM: sequence is a fixed 32-bit recurrence, never random.
import bmesh
import math
import os
import sys
from mathutils import Vector
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neuro_lib import (
    add_box_rung, add_loft, apply_body_transform, bm_with_color, count_tris,
    export_glb, hex_rgb, mesh_from_bm, render_look, clear_scene,
)
import bmesh

# Diagrammatic size: ~28 cm tall teaching helix. Long axis is vertical (glTF +y)
# so the page camera at (0, 0.3, 4.2) sees the twist, not a stack of discs.
TURNS = 8.0
BP_PER_TURN = 10.5
PITCH = 3.40          # cm / turn  (B-DNA 3.4 nm)
RADIUS = 1.15         # cm, helix radius (B-DNA radius 1 nm) — slightly fat so grooves read
BACKBONE_R = 0.28
MINOR_ANGLE = math.radians(135.0)   # strand angular separation = minor groove
# 135° minor / 225° major is the textbook B-DNA split.

# Muted rose / mauve / cream / slate — no saturated primaries.
BACKBONE = hex_rgb(0x8A92A0)      # slate sugar-phosphate
BACKBONE_5 = hex_rgb(0x9B93B8)    # the antiparallel strand in lavender-grey
BASE_A = hex_rgb(0xD8C090)        # dusty sand
BASE_T = hex_rgb(0x8B9AB8)        # dusty periwinkle
BASE_G = hex_rgb(0x8AAA90)        # dusty sage
BASE_C = hex_rgb(0xC89090)        # dusty rose

# Deterministic "gene": recurrence, ATGC.
def base_at(i):
    n = (i * 1103515245 + 12345) & 0x7FFFFFFF
    return "ATGC"[n % 4]


def pair_of(b):
    return {"A": "T", "T": "A", "G": "C", "C": "G"}[b]


def base_color(b):
    return {"A": BASE_A, "T": BASE_T, "G": BASE_G, "C": BASE_C}[b]


def helix_point(s, theta0):
    """Right-handed helix about +z (Blender Z-up).

    Originally authored along +y. `export_yup` maps blender (x, y, z) → glTF (x, z, −y),
    so a +y helix landed on glTF Z (anterior–posterior). The page camera at (0, 0.3, 4.2)
    then looked straight down the axis and the molecule read as a stack of discs.
    This is the same winding rotated +90° about X: long axis → +z → glTF +y (vertical),
    so a viewer facing the body sees the twist.
    """
    t = s * math.tau
    ang = t + theta0
    z = s * PITCH
    return Vector((RADIUS * math.cos(ang), -RADIUS * math.sin(ang), z))


def main():
    clear_scene()
    bm, layer = bm_with_color()

    n_bp = int(round(TURNS * BP_PER_TURN))
    samples = n_bp * 2  # two samples per base so the ribbon is smooth

    # Strand 0 starts at θ = 0; strand 1 at +135° (minor groove). Antiparallel:
    # strand 0 is 5' at the TOP (thick → thin going down), strand 1 is 5' at the BOTTOM.
    strands = []
    for si, theta0 in enumerate((0.0, MINOR_ANGLE)):
        pts = []
        radii = []
        twists = []
        for i in range(samples + 1):
            s = TURNS * i / samples
            p = helix_point(s, theta0)
            # Antiparallel taper: opposite 5'→3' thickness.
            u = i / samples  # 0 at bottom, 1 at top
            if si == 0:
                # 5' at top
                r = BACKBONE_R * (0.78 + 0.32 * u)
            else:
                r = BACKBONE_R * (0.78 + 0.32 * (1.0 - u))
            pts.append(p)
            radii.append(r)
            # Ribbon: flatten in the radial direction so the wide face follows the groove.
            # Twist so the ellipse's minor axis aims at the helix axis.
            twists.append(0.0)
        # Elliptical ribbon: thin radially (rx on N) / wide along B. Parallel-transport N
        # is not guaranteed radial, so we rebuild frames from the radial vector per station.
        add_loft(bm, layer, pts, radii, sides=7, color=BACKBONE if si == 0 else BACKBONE_5,
                 rx=0.62, ry=1.45, cap=True, twists=None)
        strands.append(pts)

    # Base-pair rungs. Each rung joins the two backbones at the same s, offset inward
    # so they sit between the sugars rather than spanning outside the helix.
    up = Vector((0.0, 0.0, 1.0))
    for k in range(n_bp):
        s = TURNS * k / n_bp
        p0 = helix_point(s, 0.0)
        p1 = helix_point(s, MINOR_ANGLE)
        # Pull both ends slightly toward the axis so the rung is a chord inside the tubes.
        axis_pt = Vector((0.0, 0.0, s * PITCH))
        a = p0.lerp(axis_pt, 0.22)
        b = p1.lerp(axis_pt, 0.22)
        bname = base_at(k)
        # Split the rung in two coloured halves (the actual base pair).
        mid = a.lerp(b, 0.5)
        c0 = base_color(bname)
        c1 = base_color(pair_of(bname))
        add_box_rung(bm, layer, a, mid, up, width=0.22, height=0.13, color=c0)
        add_box_rung(bm, layer, mid, b, up, width=0.22, height=0.13, color=c1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_from_bm(bm, "dna")
    # Origin-centred: LAYOUT.dna.pos [0, 0.07, -0.29] is the page placement (behind
    # the thorax). A baked body-frame offset here used to put the long axis on AP
    # after yup, which is exactly the camera-angle accident this rotation fixes.
    mid_z = (TURNS * PITCH) * 0.5
    obj.location = (0.0, 0.0, -mid_z)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    apply_body_transform(obj, (0.0, 0.0, 0.0))
    print(f"[dna] {count_tris(obj)} triangles")
    export_glb(obj, "dna.glb")
    render_look("/tmp/brain-look/dna", views=4, vertex_color=True, single=(0.55, 0.57, 0.62))


if __name__ == "__main__":
    main()
