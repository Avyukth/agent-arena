# armorcheck.py — render the skin shell at BOTH ends of the page's armor range.
#
# The page drives skin opacity from a per-harness armor value: 1.0 is an opaque plated carapace,
# 0.0 is a bare membrane you read the other organs through. Those are two different tests and a
# solid Workbench preview only ever answers the first. At armor 1.0 every dent in the silhouette
# shows; at armor 0.0 the silhouette is all that is left, and what matters is whether the organs
# inside stay legible through it.
#
# Uses EEVEE with real alpha rather than Workbench x-ray, because x-ray fades every object
# equally and the whole question is how the skin reads AGAINST opaque organs behind it.
#
# Blender --background --python tools/blender/armorcheck.py -- <skin.glb> <outdir> [inner.glb,...]
import bpy
import sys
import os
import math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SKIN = argv[0]
OUTDIR = argv[1] if len(argv) > 1 else ".renders"
INNER = argv[2].split(",") if len(argv) > 2 and argv[2] else []
SIZE = int(argv[3]) if len(argv) > 3 else 800


def load(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    return [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]


def colour_layer(objs, fallback="Color"):
    """convert.py writes the layer as "Col", but the glTF round-trip renames it to "Color".
    Hard-coding either one silently yields a WHITE material and a silver-looking organ, which
    is easy to mistake for a lighting problem. Read the name off the imported mesh instead."""
    for o in objs:
        names = [a.name for a in o.data.color_attributes]
        if names:
            return names[0]
    return fallback


def vertex_colour_material(name, alpha, blended, layer):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = nt.nodes.new("ShaderNodeVertexColor")
    col.layer_name = layer
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Alpha"].default_value = alpha
    if blended:
        # Blender renamed this between EEVEE Legacy and EEVEE Next; set whichever exists.
        for attr, value in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
            if hasattr(mat, attr):
                try:
                    setattr(mat, attr, value)
                except TypeError:
                    pass
        mat.show_transparent_back = False
        print(f"[armor]   {name}: alpha={alpha} blend_method={getattr(mat, 'blend_method', '-')} "
              f"surface_render_method={getattr(mat, 'surface_render_method', '-')}")
    return mat


def key_lights(centre, span):
    """A soft three-point rig. The page's background is near-black, so the rim matters: without
    it a translucent shell against the void loses its outline entirely."""
    # Wattage, not an arbitrary multiplier: the first rig used 900*span^2 and clipped the shell
    # to flat white, which reads as "opaque" whatever the alpha actually is.
    specs = [("key", (1.0, -1.4, 1.1), 260.0), ("fill", (-1.5, -0.9, 0.1), 90.0),
             ("rim", (-0.4, 1.6, 0.7), 200.0)]
    for name, d, power in specs:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power * span
        data.size = span * 1.4
        lamp = bpy.data.objects.new(name, data)
        lamp.location = centre + Vector(d).normalized() * span * 2.2
        direction = (centre - lamp.location).normalized()
        lamp.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(lamp)


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()

    skin_objs = load(SKIN)
    inner_objs = []
    for path in INNER:
        if os.path.exists(path):
            inner_objs += load(path)
        else:
            print(f"[armor] inner organ not built yet, skipping: {path}")

    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in skin_objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    centre = (lo + hi) / 2
    span = max(hi - lo)
    print(f"[armor] skin span {span:.3f} m, inner organs loaded: {len(inner_objs)}")

    print(f"[armor] skin colour layer: {colour_layer(skin_objs)}")
    opaque = vertex_colour_material("inner", 1.0, False, colour_layer(inner_objs))
    for o in inner_objs:
        o.data.materials.clear()
        o.data.materials.append(opaque)

    scene = bpy.context.scene
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    print(f"[armor] engine {scene.render.engine}")
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("W")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.039, 0.039, 0.059, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    key_lights(centre, span)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = span * 1.08
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    target = bpy.data.objects.new("T", None)
    target.location = centre
    bpy.context.collection.objects.link(target)
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    os.makedirs(OUTDIR, exist_ok=True)
    stem = os.path.splitext(os.path.basename(SKIN))[0]
    for label, alpha in (("armor1-carapace", 1.0), ("armor0-membrane", 0.16)):
        mat = vertex_colour_material(f"skin_{label}", alpha, alpha < 1.0,
                                     colour_layer(skin_objs))
        for o in skin_objs:
            o.data.materials.clear()
            o.data.materials.append(mat)
        for view, d in (("front", (0.0, -1.0, 0.02)), ("three-quarter", (0.62, -0.76, 0.16))):
            cam.location = centre + Vector(d).normalized() * span * 2.5
            scene.render.resolution_x = SIZE
            scene.render.resolution_y = SIZE
            path = os.path.join(OUTDIR, f"{stem}-{label}-{view}.png")
            scene.render.filepath = os.path.abspath(path)
            bpy.ops.render.render(write_still=True)
            print(f"[armor] wrote {path}")


main()
