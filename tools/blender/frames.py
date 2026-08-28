# frames.py — report each reference model's world-space centre and extent.
# If the models share one registered body frame, relative organ placement comes for free and the
# page should not re-position them by hand. Blender --background --python frames.py -- <glb>...
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

for src in argv:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    try:
        if src.lower().endswith(".obj"):
            bpy.ops.wm.obj_import(filepath=os.path.abspath(src))
        else:
            bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
    except Exception as e:
        print(f"[f] {os.path.basename(src)}: IMPORT FAILED {e}")
        continue
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    n = 0
    for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
        n += 1
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    c = (lo + hi) / 2
    print(f"[f] {os.path.basename(src):32s} parts={n:4d} "
          f"centre=({c.x:+.3f},{c.y:+.3f},{c.z:+.3f}) "
          f"size=({hi.x-lo.x:.3f},{hi.y-lo.y:.3f},{hi.z-lo.z:.3f})")
