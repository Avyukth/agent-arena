# skin.py — SUPERSEDED. Kept for the record; assets/organs/skin.glb now comes from the HRA
# reference model via tools/blender/recipes/skin.json, not from this script.
#
# Running this file OVERWRITES assets/organs/skin.glb with the procedural torso. Don't, unless
# you mean to. Both were built and rendered side by side at armor 1.0 and armor 0.0; the HRA
# shell won on every axis (whole body vs torso-only, scanned anatomy vs a lofted superellipse,
# and — decisively — it is registered to the same body frame as every other HRA organ, so the
# vasculature sits inside it correctly with no offsets). The loft technique this file documents
# is still the one that worked for the skeleton; see BUILD-NOTES 12.13.
#
# skin.py — the body envelope: the torso silhouette every other organ lives inside.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/skin.py
# Look: tools/blender/look.sh skin
#
# This is a LOFT through the reference's measured stations (ANATOMY-REFERENCE section 14), not
# a capsule. What makes it read as a human torso rather than a pill:
#   - shoulders flaring to +/-23 cm over the 7 cm below the neck (the trapezius slope), then
#     narrowing to +/-17 at the armpit;
#   - a chest that is DEEPEST at the nipple line (z +12, ~22 cm front to back) and whose
#     cross-section is a rounded rectangle, flatter front and back — the superellipse exponent
#     carries that;
#   - a waist pinch at +/-14 at y -30, a belly at y -35, and hips back out to +/-17 at y -44;
#   - a back that is essentially flat at z ~ -11 from the shoulders to the hips. The table's
#     one -9 entry at the shoulders is the sloping top surface, not the back plane; taken
#     literally it put the scapulae outside the body, so the back holds -11.2 from y +1 down.
#
# The page drives this shell with a per-harness `armor` value (1.0 = opaque plated carapace
# with a seam lattice, 0.0 = bare membrane you see straight through). That response lives in
# js/organs.js and js/scene.js, not here. What this file owes those shaders is a mesh that is
# SINGLE-SHELLED, closed, evenly quadded and outward-facing: an inverted or doubled normal
# shows up as a black patch at armor 1.0 and as a ghost silhouette at armor 0.0.
#
# DETERMINISM: no randomness. Every station below is authored from the reference table.
import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bonekit import (B, SKIN_TAN, bake_zone_colors, clear_scene, enforce_budget, export,
                      scale_to_scene, smooth, tri_count, zone_material)

TAG = "skin"
TRI_BUDGET = 4200
RING = 36         # points around each cross-section
BODY_RINGS = 44   # cross-sections resampled off the station table

# (y, half-width x, z back, z front, superellipse exponent)
# The exponent ramps GENTLY from 2.2 (round, at the neck and crotch) to 2.8 (rounded
# rectangle, flatter front and back, at the chest). Stepping it 2.55 -> 2.8 -> 3.0 over four
# centimetres put a visible dark band across the upper chest where the cross-section changed
# shape faster than the surface curved.
# Rows marked * are verbatim from the reference's body-envelope table; the rest interpolate it
# so the shoulder slope and the hip flare are surfaces rather than cone joints.
STATIONS = [
    # DEVIATION, deliberate: the reference's table centres the neck on z 0 (-6 -> +6), but its
    # own spine sits at z -8 with spinous processes reaching -10, so a neck centred on the
    # sternal notch leaves the cervical vertebrae outside the body — tools/blender/fitcheck.py
    # measured that breach at 3.6 cm. The half-width (6) and the 12 cm depth the table gives are
    # both kept; only the CENTRE moves back, to where a neck actually sits behind the notch.
    (11.0, 5.0, -9.8, 0.2, 2.20),
    (7.0, 6.0, -10.6, 1.4, 2.22),       # * neck (half-width 6, depth 12, centre shifted back)
    (5.6, 8.6, -10.6, 3.0, 2.26),      #   THE TRAPEZIUS SLOPE. The first iteration crammed
    (4.2, 11.6, -10.2, 5.0, 2.31),      #   17 cm of widening into the last 2 cm above the
    (2.8, 15.0, -9.8, 6.6, 2.37),      #   acromion; the result was a horizontal shelf and
    (1.4, 18.6, -10.2, 8.2, 2.43),       #   the silhouette read as a coat hanger. Spread evenly
    (0.4, 21.4, -10.7, 9.4, 2.47),       #   over the whole 7 cm it reads as a shoulder.
    (0.0, 22.6, -11.0, 10.0, 2.50),      # * shoulders (deltoid outer)
    (-1.2, 23.0, -11.2, 10.3, 2.55),    #   widest a little BELOW the acromion, as a deltoid is
    (-2.8, 22.4, -11.2, 10.5, 2.61),
    (-4.6, 20.6, -11.2, 10.7, 2.66),   #   easing the curvature under the deltoid: the arm
    (-5.8, 18.8, -11.2, 10.85, 2.71),  #   would fill this undercut on a real body, so on an
    (-7.0, 17.0, -11.2, 11.0, 2.76),   # * armless shell it has to be a soft transition
    (-12.0, 16.5, -11.2, 12.0, 2.80),   # * nipple line, chest deepest
    (-16.0, 15.8, -11.2, 11.2, 2.74),
    (-20.0, 15.0, -11.2, 10.0, 2.63),   # * costal margin
    (-25.0, 14.4, -10.5, 9.7, 2.50),
    (-30.0, 14.0, -10.0, 9.5, 2.40),    # * waist, narrowest
    (-35.0, 14.5, -10.0, 10.0, 2.32),   # * umbilicus, belly
    (-40.0, 15.9, -10.5, 9.6, 2.30),
    (-44.0, 17.0, -11.0, 9.0, 2.34),    # * hip / greater trochanter
    (-47.5, 16.4, -11.0, 8.6, 2.34),
    (-50.0, 14.6, -10.4, 8.0, 2.28),    # * pubis
    (-52.0, 11.6, -9.6, 7.0, 2.20),
]
# Cap rings, as (width fraction, distance past the end station) sampled off a HEMISPHERE:
# frac = cos(theta), lift = reach * sin(theta). Linear fractions gave a cone with a spike on
# top that read as a nipple on the neck stump; the sine/cosine pair gives a proper dome.
CAP_ANGLES = (22.0, 43.0, 62.0, 79.0)
TOP_REACH, BOTTOM_REACH = 5.4, 3.6   # the neck stump is narrow, the crotch cut is wide


def cap_rings(reach):
    return [(math.cos(math.radians(a)), reach * math.sin(math.radians(a))) for a in CAP_ANGLES]


def station_at(stations, y):
    """Catmull-Rom through the station table at one y.

    Lofting the authored rows directly leaves a crease wherever the rate of change jumps —
    most visibly at the shoulder, where the widening stops and the narrowing into the armpit
    begins, and the silhouette grew a hard-edged wing. Interpolating first turns every one of
    those joints into a surface. Width is clamped so the spline cannot overshoot the
    reference's +/-23 cm shoulder.
    """
    ys = [s[0] for s in stations]
    j = 0
    while j < len(stations) - 2 and y < ys[j + 1]:
        j += 1
    t = 0.0 if ys[j] == ys[j + 1] else (ys[j] - y) / (ys[j] - ys[j + 1])
    p0 = stations[max(0, j - 1)]
    p1, p2 = stations[j], stations[j + 1]
    p3 = stations[min(len(stations) - 1, j + 2)]
    t2, t3 = t * t, t * t * t
    row = [y]
    for c in range(1, 5):
        row.append(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t
                          + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                          + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3))
    row[1] = min(row[1], 23.0)
    return tuple(row)


def resample(stations, count, dense=600):
    """`count` cross-sections spaced evenly along the ARC LENGTH of the silhouette, not
    evenly in y.

    Sampling uniformly in y spent four ring rows on the whole 7 cm trapezius slope — where the
    half-width triples — and thirty on the nearly cylindrical abdomen, so the shoulder stayed
    faceted no matter how smooth the underlying spline was. Arc length puts the rings where the
    surface actually turns.
    """
    y0, y1 = stations[0][0], stations[-1][0]
    fine = [station_at(stations, y0 + (y1 - y0) * i / (dense - 1.0)) for i in range(dense)]
    cum = [0.0]
    for a, b in zip(fine, fine[1:]):
        dy, dw, dz = b[0] - a[0], b[1] - a[1], b[3] - a[3]
        cum.append(cum[-1] + math.sqrt(dy * dy + dw * dw + dz * dz))
    total = cum[-1]
    out, k = [], 0
    for i in range(count):
        target = total * i / (count - 1.0)
        while k < len(cum) - 2 and cum[k + 1] < target:
            k += 1
        span = cum[k + 1] - cum[k]
        f = 0.0 if span <= 0 else (target - cum[k]) / span
        out.append(station_at(stations, fine[k][0] + (fine[k + 1][0] - fine[k][0]) * f))
    return out


def superellipse(a, zc, zh, n, k):
    """One ring point. |x/a|^n + |z/zh|^n = 1, parameterised so n=2 is an ellipse and n=3 a
    rounded rectangle. The chest wants ~3 (flatter front and back), the belly ~2.3."""
    t = 2.0 * math.pi * k / RING
    c, s = math.cos(t), math.sin(t)
    e = 2.0 / n
    x = a * math.copysign(abs(c) ** e, c)
    z = zc + zh * math.copysign(abs(s) ** e, s)
    return x, z


def ring_points(y, a, zb, zf, n):
    zc = (zf + zb) * 0.5
    zh = (zf - zb) * 0.5
    return [superellipse(a, zc, zh, n, k) for k in range(RING)]


def build_shell(bm):
    rings = []
    body = resample(STATIONS, BODY_RINGS)
    # top cap, shrinking rings above the neck station, then the body, then the bottom cap
    top = body[0]
    for frac, lift in reversed(cap_rings(TOP_REACH)):
        y, a, zb, zf, n = top
        zc, zh = (zf + zb) * 0.5, (zf - zb) * 0.5
        rings.append((y + lift, ring_points(y, a * frac, zc - zh * frac, zc + zh * frac, n)))
    for st in body:
        rings.append((st[0], ring_points(*st)))
    bot = body[-1]
    for frac, drop in cap_rings(BOTTOM_REACH):
        y, a, zb, zf, n = bot
        zc, zh = (zf + zb) * 0.5, (zf - zb) * 0.5
        rings.append((y - drop, ring_points(y, a * frac, zc - zh * frac, zc + zh * frac, n)))

    verts = [[bm.verts.new(B(p[0], y, p[1])) for p in pts] for (y, pts) in rings]
    for lower, upper in zip(verts, verts[1:]):
        for k in range(RING):
            k2 = (k + 1) % RING
            bm.faces.new((lower[k], lower[k2], upper[k2], upper[k]))
    # poles: one vertex each, fanned to the end rings, so the shell is genuinely closed
    for idx, dy in ((0, max(0.15, TOP_REACH - cap_rings(TOP_REACH)[-1][1])),
                    (-1, -max(0.15, BOTTOM_REACH - cap_rings(BOTTOM_REACH)[-1][1]))):
        y_end, pts = rings[idx]
        zc = sum(p[1] for p in pts) / len(pts)
        pole = bm.verts.new(B(0.0, y_end + dy, zc))
        row = verts[idx]
        for k in range(RING):
            bm.faces.new((row[k], row[(k + 1) % RING], pole))


def main():
    clear_scene()
    bm = bmesh.new()
    build_shell(bm)
    # A single pass over the whole shell: every face is reachable from every other, so this
    # orients the entire surface consistently. Then flip once if it came out inside-out —
    # a shell whose normals point inward renders as a black hole under the armor shader.
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SkinShell")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Skin", mesh)
    bpy.context.collection.objects.link(obj)

    check_outward(obj)
    print(f"[{TAG}] shell: {tri_count(obj)} triangles, "
          f"{len(obj.data.polygons)} quads, non-manifold edges: {non_manifold(obj)}")
    enforce_budget(obj, TRI_BUDGET, TAG)
    smooth(obj, 60.0)
    # ONE material zone, honestly. Skin is a single tissue and inventing colour bands on it
    # would be decoration, not anatomy. What it does get is a curvature term: the concave
    # regions — the armpit undercut, the waist, the groove under the deltoid — sink a little
    # darker, which is the same trick that makes shallow brain sulci read deep, and it stops
    # the shell going flat and formless at armor 1.0 where the shader has nothing to see
    # through.
    zone_material(obj, SKIN_TAN, "Skin")
    bake_zone_colors(obj, TAG, roughness=0.78, shade=concavity_shade(obj))
    scale_to_scene(obj)
    export(obj, "skin.glb", TAG)


def concavity_shade(obj, strength=0.30):
    """Per-vertex ambient-occlusion stand-in. For each vertex, the mean of its neighbours
    displaced along the vertex normal is positive on a concave patch and negative on a convex
    one; darken by the positive part."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    factor = {}
    for v in bm.verts:
        linked = [e.other_vert(v) for e in v.link_edges]
        if not linked:
            continue
        mean = Vector((0.0, 0.0, 0.0))
        for n in linked:
            mean += n.co
        mean /= len(linked)
        scale = sum((n.co - v.co).length for n in linked) / len(linked)
        d = (mean - v.co).dot(v.normal) / max(scale, 1e-6)
        factor[v.index] = 1.0 - strength * max(0.0, min(1.0, d * 2.2))
    bm.free()
    lo = min(factor.values()) if factor else 1.0
    print(f"[{TAG}] concavity shading: deepest recess at {100 * (1 - lo):.0f}% darker")
    return lambda i, co, no: factor.get(i, 1.0)


def non_manifold(obj):
    """Count edges not shared by exactly two faces. Must be 0 for a single closed shell."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.free()
    return bad


def check_outward(obj):
    """Signed volume of the closed shell. Positive means the winding faces outward; if the
    recalc landed the other way, flip the whole mesh rather than shipping inverted normals."""
    me = obj.data
    total = 0.0
    for poly in me.polygons:
        vs = [me.vertices[i].co for i in poly.vertices]
        for i in range(1, len(vs) - 1):
            a, b, c = vs[0], vs[i], vs[i + 1]
            total += a.dot(b.cross(c)) / 6.0
    print(f"[{TAG}] signed volume {total:.1f} cm3 (positive = normals outward)")
    if total < 0:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        print(f"[{TAG}] flipped: shell was inside-out")


if __name__ == "__main__":
    main()
