# checkcolor.py — does the exported glb actually carry per-part vertex colours?
# A "form" preview is monochrome and a vertex preview can fail for its own reasons, so this
# reads the data directly and reports the distinct colours present.
# Blender --background --python tools/blender/checkcolor.py -- <glb>
import bpy, sys, os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(GLB))
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    attrs = list(o.data.color_attributes)
    print(f"[cc] {o.name}: color_attributes={[a.name for a in attrs]}")
    for a in attrs:
        buckets = {}
        for d in a.data:
            key = tuple(round(c, 2) for c in list(d.color)[:3])
            buckets[key] = buckets.get(key, 0) + 1
        top = sorted(buckets.items(), key=lambda kv: -kv[1])[:8]
        print(f"[cc]   '{a.name}' domain={a.domain} distinct={len(buckets)} top={top}")
    print(f"[cc]   materials={[m.name for m in o.data.materials]}")
