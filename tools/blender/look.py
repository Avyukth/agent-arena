# look.py — the vision-in-the-loop renderer for the skeletal/envelope organs.
#
# preview.py renders a plain turntable. This one renders the views that actually decide the
# naming test for these three organs: a straight ANTERIOR view (the costal arch, the finger
# fan), a LATERAL view (the spine's S-curve, the rib slope), a three-quarter, and — because
# the page scales hands from 0.4x to 2.2x by tool count — a deliberately TINY render, so the
# silhouette gets judged at the size it will actually be seen.
#
# Run: Blender --background --python tools/blender/look.py -- <glb> <outdir> [size]
import bpy
import sys
import os
import math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]
OUTDIR = argv[1] if len(argv) > 1 else "."
SIZE = int(argv[2]) if len(argv) > 2 else 900
# Optional "lo,hi" fractions of the vertical extent to zoom in on (0,0.3 = the bottom third).
# The hand is a fifth of the limb's height; without this it is 40 px of an 900 px render.
FOCUS = [float(v) for v in argv[3].split(",")] if len(argv) > 3 else None

# (name, camera direction in Blender space, pixel size). Blender is Z-up here and the glTF
# importer restores that frame, so -Y is anterior, +X is the body's left, +Z is superior.
VIEWS = [
    ("front", (0.0, -1.0, 0.06), SIZE),
    ("three-quarter", (0.66, -0.72, 0.22), SIZE),
    ("side", (1.0, -0.04, 0.06), SIZE),
    ("back", (0.0, 1.0, 0.06), SIZE),
    ("tiny", (0.5, -0.82, 0.18), 200),   # legibility at page scale
]


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    # A comma-separated list loads several organs into one scene — the fit check that proves
    # they share a body frame and a scale, which no single-organ render can show.
    for path in GLB.split(","):
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        print("[look] NO MESH IMPORTED")
        return
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    tris = 0
    for o in meshes:
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    ctr = (lo + hi) / 2
    span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) or 1.0
    print(f"[look] triangles={tris}")
    print(f"[look] extent cm  left/right={100*(hi.x-lo.x):.1f}  "
          f"front/back={100*(hi.y-lo.y):.1f}  up/down={100*(hi.z-lo.z):.1f}")
    print(f"[look] centre cm  x={100*ctr.x:.1f} z_ant={-100*ctr.y:.1f} y_sup={100*ctr.z:.1f}")

    if FOCUS:
        z0 = lo.z + (hi.z - lo.z) * FOCUS[0]
        z1 = lo.z + (hi.z - lo.z) * FOCUS[1]
        band = [(o.matrix_world @ v.co) for o in meshes for v in o.data.vertices
                if z0 <= (o.matrix_world @ v.co).z <= z1]
        if band:
            blo = Vector((min(p.x for p in band), min(p.y for p in band), z0))
            bhi = Vector((max(p.x for p in band), max(p.y for p in band), z1))
            ctr = (blo + bhi) / 2
            span = max(bhi.x - blo.x, bhi.y - blo.y, bhi.z - blo.z) or span
            print(f"[look] focus band y {100*z0:.1f}..{100*z1:.1f} cm, span {100*span:.1f} cm")

    target = bpy.data.objects.new("Target", None)
    target.location = ctr
    bpy.context.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"          # ortho keeps proportions honest for an anatomy check
    cam_data.ortho_scale = span * 1.12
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

    # Render the SHIPPED colour. The organs carry their material zones as a COLOR_0 vertex
    # attribute, so a single-colour preview cannot show whether the zones are there at all —
    # which is the thing that most needs looking at now.
    coloured = any(len(o.data.color_attributes) for o in meshes)
    if coloured:
        sh.color_type = "VERTEX"
        print("[look] rendering COLOR_0 vertex colours")
    else:
        sh.color_type = "SINGLE"
        sh.single_color = (0.86, 0.83, 0.74)
        print("[look] no colour attribute — falling back to flat ivory")
    # COLOR_0 is linear; AgX (Blender's default) would desaturate it into a different palette.
    scene.view_settings.view_transform = "Standard"

    # The page's background is #0a0a0f, not the reference's cream, so judge the organs against
    # the dark they will actually sit on: a muted palette that reads on cream can go muddy here.
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.039, 0.039, 0.059)

    # Cavity shading exposes creases, but it also multiplies the colour down. At full strength
    # it hides the zone separation it was added to check, so it runs at about half here;
    # LOOK_PLAIN=1 turns it off entirely for a pure colour read.
    sh.show_cavity = os.environ.get("LOOK_PLAIN") != "1"
    sh.cavity_type = "BOTH"
    sh.curvature_ridge_factor = 0.45
    sh.curvature_valley_factor = 0.55
    sh.show_shadows = True
    scene.render.image_settings.file_format = "PNG"

    os.makedirs(OUTDIR, exist_ok=True)
    stem = "-".join(os.path.splitext(os.path.basename(p))[0] for p in GLB.split(","))
    for name, d, px in VIEWS:
        v = Vector(d).normalized()
        cam.location = ctr + v * span * 3.0
        scene.render.resolution_x = px
        scene.render.resolution_y = px
        path = os.path.join(OUTDIR, f"{stem}-{name}.png")
        scene.render.filepath = os.path.abspath(path)
        bpy.ops.render.render(write_still=True)
        print(f"[look] wrote {path}")


main()
