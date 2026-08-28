# preview.py — render turntable views of an exported organ so a human (or a vision-capable
# agent) can LOOK at the geometry instead of trusting that the code was right.
#
# This is the vision-in-the-loop half of the pipeline: model -> render -> look -> fix.
#
# Run: Blender --background --python tools/blender/preview.py -- <glb> <out.png> [views] [color]
#   color: "form" (default, flat red + cavity — judges silhouette) or "vertex" (shows the baked
#   per-part colours). Gate colour with "vertex": a "form" render is monochrome and will happily
#   hide a part that was coloured wrong.
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0] if argv else "assets/organs/heart.glb"
OUT = argv[1] if len(argv) > 1 else "/tmp/organ-preview.png"
VIEWS = int(argv[2]) if len(argv) > 2 else 3
COLOR = argv[3] if len(argv) > 3 else "form"


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    bpy.ops.import_scene.gltf(filepath=os.path.abspath(GLB))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        print("[preview] NO MESH IMPORTED")
        return

    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    faces = 0
    for o in meshes:
        faces += len(o.data.polygons)
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    ctr = (lo + hi) / 2
    span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) or 1.0
    print(f"[preview] faces={faces} span={span:.4f} centre=({ctr.x:.3f},{ctr.y:.3f},{ctr.z:.3f})")
    print(f"[preview] extent x={hi.x-lo.x:.4f} y={hi.y-lo.y:.4f} z={hi.z-lo.z:.4f}")

    # An empty at the centre gives the camera something to track — far more reliable than
    # hand-computing euler angles.
    target = bpy.data.objects.new("Target", None)
    target.location = ctr
    bpy.context.collection.objects.link(target)

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    scene = bpy.context.scene
    # Workbench with cavity shading: no lighting rig needed and creases/lobes read clearly,
    # which is exactly what we need to judge whether a shape is anatomically recognizable.
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.studio_light = "Default"
    if COLOR == "vertex":
        shading.color_type = "VERTEX"
    else:
        shading.color_type = "SINGLE"
        shading.single_color = (0.72, 0.22, 0.20)
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.curvature_ridge_factor = 1.0
    shading.curvature_valley_factor = 1.0
    shading.show_shadows = True
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    for i in range(VIEWS):
        ang = math.pi * 2 * i / VIEWS
        d = span * 2.4
        cam.location = ctr + Vector((math.sin(ang) * d, -math.cos(ang) * d, span * 0.35))
        path = OUT if VIEWS == 1 else OUT.replace(".png", f"-{i}.png")
        scene.render.filepath = os.path.abspath(path)
        bpy.ops.render.render(write_still=True)
        print(f"[preview] wrote {path}")


main()
