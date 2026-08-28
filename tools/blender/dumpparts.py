# dumpparts.py — print every named part of a reference model, one per line, largest first.
#
# inspect.py prints only the top 15 by triangle count, which is the right summary for choosing a
# budget but not enough to audit colour rules: the parts that break a rule are usually small.
# Pipe this into colouraudit.py.
#
# Blender --background --python tools/blender/dumpparts.py -- <in.glb> [--names-only]
import bpy
import sys
import os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = argv[0]
NAMES_ONLY = "--names-only" in argv

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(SRC))


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in sorted(meshes, key=tris, reverse=True):
    print(o.name if NAMES_ONLY else f"[part] {tris(o):7d}  {o.name}")
