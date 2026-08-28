# tally.py — total triangles and bytes across the organ set.
#
# BUILD-NOTES 12.5 sets a 60k triangle budget for the whole body, but nothing enforced it, and
# assets/organs/*.glb were not counted in check.mjs's byte budgets either. A budget nobody
# measures is a claim, not a budget.
#
# Blender --background --python tools/blender/tally.py -- <glb-or-dir> [more ...]
import bpy, sys, os, glob

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
paths = []
for a in argv:
    paths.extend(sorted(glob.glob(os.path.join(a, "*.glb"))) if os.path.isdir(a) else [a])

total_tris = 0
total_bytes = 0
rows = []
for p in paths:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    try:
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(p))
    except Exception as e:
        print(f"[tally] {os.path.basename(p)}: IMPORT FAILED {e}")
        continue
    t = sum(sum(len(f.vertices) - 2 for f in o.data.polygons)
            for o in bpy.context.scene.objects if o.type == "MESH")
    b = os.path.getsize(p)
    total_tris += t
    total_bytes += b
    rows.append((os.path.splitext(os.path.basename(p))[0], t, b))

for name, t, b in sorted(rows, key=lambda r: -r[1]):
    print(f"[tally] {name:16s} {t:7d} tris  {b/1024:8.1f} KB")
print(f"[tally] {'TOTAL':16s} {total_tris:7d} tris  {total_bytes/1024:8.1f} KB  "
      f"across {len(rows)} organs")
print(f"[tally] BUILD-NOTES 12.5 budget: 60000 tris -> "
      f"{'OVER by %d' % (total_tris - 60000) if total_tris > 60000 else 'within'}")
