# spread.py — per-part bounding boxes, to find the part responsible for a suspicious extent.
#
# An organ's overall centre and size can look wrong for two very different reasons: the whole
# group is misplaced, or ONE stray part drags the bounding box. Those need opposite fixes, and
# the group-level numbers zextract prints cannot tell them apart.
#
# Blender --background --python tools/blender/spread.py -- <glb> [axis]
#   axis: x|y|z (default x) — sorts by that axis's minimum, and flags parts whose centre sits
#   more than 3 standard deviations from the median.
import bpy
import sys
import os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]
AXIS = {"x": 0, "y": 1, "z": 2}.get(argv[1].lower() if len(argv) > 1 else "x", 0)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(GLB))

rows = []
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    ws = [o.matrix_world @ v.co for v in o.data.vertices]
    if not ws:
        continue
    lo = min(w[AXIS] for w in ws)
    hi = max(w[AXIS] for w in ws)
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    rows.append((lo, hi, (lo + hi) / 2, tris, o.name))

rows.sort()
centres = sorted(r[2] for r in rows)
median = centres[len(centres) // 2]
name = "xyz"[AXIS]
print(f"[spread] {len(rows)} parts, axis {name}, median centre {median:+.4f} m")
print(f"[spread] group extent {min(r[0] for r in rows):+.4f} .. {max(r[1] for r in rows):+.4f} m")
print(f"[spread] --- 8 most negative and 8 most positive by {name} ---")
for lo, hi, c, t, n in rows[:8] + rows[-8:]:
    flag = "  <-- OUTLIER" if abs(c - median) > 0.25 else ""
    print(f"[spread] {lo:+.4f}..{hi:+.4f}  centre {c:+.4f}  {t:6d} tris  {n}{flag}")

far = [r for r in rows if abs(r[2] - median) > 0.25]
print(f"[spread] {len(far)} part(s) more than 25 cm off the median centre, "
      f"{sum(r[3] for r in far)} tris")
for lo, hi, c, t, n in sorted(far, key=lambda r: -abs(r[2] - median)):
    print(f"[spread]   {c:+.4f}  {t:6d}  {n}")
