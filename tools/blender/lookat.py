# lookat.py — vision-in-the-loop viewer for the multi-part organ systems.
#
# preview.py renders the whole bounding box in one flat colour. That is fine for a single
# compact organ like the heart, but the immune system spans neck to groin, so its spleen is
# eight pixels wide in that framing and the per-tissue colours (green lymph, purple spleen,
# pink thymus) are invisible. This renders VERTEX COLOURS and can frame a named region of the
# body so a feature can actually be judged.
#
# Run:
#   Blender --background --python tools/blender/lookat.py -- <glb> <out.png> [views] \
#           [--focus x,y,z,radius_cm] [--front]
#   coordinates are BODY FRAME cm (x left, y superior, z anterior) — the same numbers as
#   ANATOMY-REFERENCE.md, so you can point it straight at "spleen at (11,-19,-6)".
import bpy
import sys
import os
import math
from mathutils import Vector

CM = 0.01

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pos = [a for a in argv if not a.startswith("--")]
flags = [a for a in argv if a.startswith("--")]

GLB = pos[0] if pos else "assets/organs/immune.glb"
OUT = pos[1] if len(pos) > 1 else "/tmp/organ-lookat.png"
VIEWS = int(pos[2]) if len(pos) > 2 else 3

FOCUS = None
for f in flags:
    if f.startswith("--focus="):
        x, y, z, r = (float(v) for v in f.split("=", 1)[1].split(","))
        FOCUS = (Vector((x * CM, y * CM, z * CM)), r * CM)
FRONT_ONLY = "--front" in flags


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(GLB))

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        print("[lookat] NO MESH IMPORTED")
        return

    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    tris = 0
    has_col = False
    for o in meshes:
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
        has_col = has_col or bool(o.data.color_attributes)
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    # the importer brings glTF Y-up back into Blender Z-up, so body y is world z and
    # body z is -world y again.
    print(f"[lookat] tris={tris} vertex_colours={has_col}")
    print(f"[lookat] body-frame extent cm: x {lo.x / CM:+.1f}..{hi.x / CM:+.1f}  "
          f"y {lo.z / CM:+.1f}..{hi.z / CM:+.1f}  z {-hi.y / CM:+.1f}..{-lo.y / CM:+.1f}")

    if FOCUS is not None:
        bx, by, bz = FOCUS[0]                    # body-frame -> blender world
        ctr = Vector((bx, -bz, by))
        span = FOCUS[1] * 2.0
    else:
        ctr = (lo + hi) / 2
        span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) or 1.0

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
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.studio_light = "Default"
    sh.color_type = "VERTEX" if has_col else "SINGLE"
    sh.single_color = (0.72, 0.42, 0.40)
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.curvature_ridge_factor = 1.0
    sh.curvature_valley_factor = 1.0
    sh.show_shadows = True
    scene.render.resolution_x = 800
    scene.render.resolution_y = 800
    scene.render.film_transparent = False
    scene.world = scene.world or bpy.data.worlds.new("W")
    scene.render.image_settings.file_format = "PNG"

    for i in range(VIEWS):
        # view 0 is dead-on ANTERIOR (how the page shows the body); the rest orbit
        ang = 0.0 if FRONT_ONLY else math.pi * 2 * i / VIEWS
        d = span * 1.9
        cam.location = ctr + Vector((math.sin(ang) * d, -math.cos(ang) * d, span * 0.22))
        path = OUT if VIEWS == 1 else OUT.replace(".png", f"-{i}.png")
        scene.render.filepath = os.path.abspath(path)
        bpy.ops.render.render(write_still=True)
        print(f"[lookat] wrote {path}")


main()
