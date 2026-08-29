# parentcheck.py — does this glb use object PARENTING?
#
# It matters for any code that adjusts object transforms in bulk. convert.py registers Z-Anatomy
# sources by adding a constant to every object's location; if the objects are parented, a child
# inherits the parent's shift AND applies its own, so it moves twice and the organ scatters.
#
# Blender --background --python tools/blender/parentcheck.py -- <glb>
import bpy
import sys
import os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(argv[0]))

objs = list(bpy.context.scene.objects)
meshes = [o for o in objs if o.type == "MESH"]
parented = [o for o in meshes if o.parent is not None]
kinds = {}
for o in objs:
    kinds[o.type] = kinds.get(o.type, 0) + 1
print(f"[pc] objects={len(objs)} meshes={len(meshes)} parented_meshes={len(parented)}")
print(f"[pc] types={kinds}")
for o in parented[:6]:
    print(f"[pc]   {o.name}  parent={o.parent.name} ({o.parent.type})")
nonzero = [o for o in meshes if tuple(o.location) != (0.0, 0.0, 0.0)]
print(f"[pc] meshes with non-zero object location: {len(nonzero)}")
