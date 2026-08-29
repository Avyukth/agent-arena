# zinventory.py — list what is inside the Z-Anatomy .blend, so recipes can name real objects.
#
# Z-Anatomy ships as ONE 307 MB Startup.blend rather than per-organ files, so unlike the HRA
# and BodyParts3D sources there is no filename to select on: every structure is a named Blender
# object inside a single scene. This dumps that name list.
#
#   Blender --background --python tools/blender/zinventory.py -- <Startup.blend> [keyword ...]
#
# Keywords filter case-insensitively; with none, prints the largest objects and a collection map.
import bpy, sys, os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND = argv[0]
KEYWORDS = [k.lower() for k in argv[1:]]


def tris(o):
    try:
        return sum(len(p.vertices) - 2 for p in o.data.polygons)
    except Exception:
        return 0


bpy.ops.wm.open_mainfile(filepath=os.path.abspath(BLEND))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print(f"[z] objects total {len(bpy.data.objects)}, meshes {len(meshes)}, "
      f"collections {len(bpy.data.collections)}")

if KEYWORDS:
    for kw in KEYWORDS:
        hit = [o for o in meshes if kw in o.name.lower()]
        total = sum(tris(o) for o in hit)
        print(f"[z] kw '{kw}': {len(hit)} objects, {total} tris"
              + ("" if hit else "   -- ABSENT"))
        for o in sorted(hit, key=tris, reverse=True)[:12]:
            print(f"[z]     {o.name}  ({tris(o)} tris)")
else:
    print("[z] --- collections ---")
    for c in sorted(bpy.data.collections, key=lambda c: -len(c.objects))[:40]:
        print(f"[z]   {c.name}: {len(c.objects)} objects")
    print("[z] --- largest meshes ---")
    for o in sorted(meshes, key=tris, reverse=True)[:40]:
        print(f"[z]   {o.name}  ({tris(o)} tris)")
