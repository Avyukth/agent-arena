# inspect.py — list the named parts of a reference model, so a build can pick the ones it needs.
# Blender --background --python tools/blender/inspect.py -- <in.glb> [keyword ...]
import bpy, sys, os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = argv[0]
KEYWORDS = [k.lower() for k in argv[1:]]


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(SRC))
ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
print(f"[q] {os.path.basename(SRC)}: {len(ms)} parts, {sum(tris(o) for o in ms)} tris")

for kw in KEYWORDS:
    hit = [o for o in ms if kw in o.name.lower()]
    print(f"[q] kw '{kw}': {len(hit)} parts, {sum(tris(o) for o in hit)} tris"
          + (f"  e.g. {hit[0].name}" if hit else "  -- ABSENT"))

for o in sorted(ms, key=tris, reverse=True)[:15]:
    print(f"[q] BIG {o.name} {tris(o)}")
