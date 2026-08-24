# heart.py — PROOF OF PIPELINE: model an anatomically-shaped heart in Blender, headless,
# and export it as glTF for the three.js page.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/heart.py
#
# WHY BLENDER: the first version of this page built organs from three.js primitives and they
# read as coloured blobs. Blender gives us metaball→mesh conversion, remeshing and exact
# decimation to a triangle budget — the tools that turn "a lumpy sphere" into "a heart".
#
# ANATOMY (from ANATOMY-REFERENCE.md, all cm in the body frame: origin sternal notch,
# +x anatomical LEFT, +y superior, +z anterior):
#   - the heart is a BLUNT CONE, not a valentine; 12 x 8.5 x 6 cm, ~300 g
#   - centred near (+9, -16, +4), apex pointing down-forward-LEFT at ~45 degrees
#   - two atria above, two ventricles tapering to that apex
#   - great vessels are the recognition cue: aortic arch candy-canes over the top,
#     pulmonary trunk crosses IN FRONT of the aorta, SVC enters upper right
#
# DETERMINISM: no randomness anywhere. Same script always produces the same mesh, which is
# what keeps the page's snapshot() reproducible across loads.
import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
TRI_BUDGET = 9000  # per BUILD-NOTES section 12.5


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.metaballs, bpy.data.objects, bpy.data.materials):
        for item in list(block):
            block.remove(item)


def add_meta(mball_obj, loc, radius, stiffness=2.0, scale=(1, 1, 1), rot=(0, 0, 0)):
    """One metaball element. Overlapping elements fuse into a single organic surface —
    this is what gives chambers that flow into each other instead of separate spheres."""
    el = mball_obj.data.elements.new()
    el.co = Vector(loc)
    el.radius = radius
    el.stiffness = stiffness
    el.size_x, el.size_y, el.size_z = 0.0, 0.0, 0.0
    return el


def build_heart():
    """Blunt cone body: two ventricles tapering to an apex, two atria sitting above."""
    mball = bpy.data.metaballs.new("HeartMeta")
    mball.resolution = 0.07          # surface detail before remesh
    mball.render_resolution = 0.08
    obj = bpy.data.objects.new("HeartMeta", mball)
    bpy.context.collection.objects.link(obj)

    # Body is built in a local frame in cm: +y up toward the base (atria), apex at -y.
    # LEFT ventricle — the big muscular one, forms most of the apex and the left border.
    add_meta(obj, (-0.6, -1.2, 0.0), 2.9, 2.6)
    add_meta(obj, (-0.9, -2.6, 0.2), 2.4, 2.6)
    add_meta(obj, (-1.1, -3.9, 0.3), 1.7, 2.8)   # tapering toward the apex
    add_meta(obj, (-1.25, -5.6, 0.45), 0.95, 3.2)  # the APEX itself
    # RIGHT ventricle — sits anterior and to the right, thinner walled, wraps the front.
    add_meta(obj, (1.6, -1.4, 1.2), 2.5, 2.6)
    add_meta(obj, (1.4, -2.8, 1.3), 1.9, 2.8)
    add_meta(obj, (0.5, -3.9, 1.05), 1.3, 3.0)
    # ATRIA — above the ventricles, wider, slightly posterior.
    add_meta(obj, (-1.5, 2.0, -0.8), 2.15, 2.4)   # left atrium (posterior)
    add_meta(obj, (2.0, 1.7, 0.1), 2.05, 2.4)     # right atrium
    add_meta(obj, (0.2, 0.3, 0.0), 2.2, 2.2)    # the mass where all four chambers meet
    return obj


def metaball_to_mesh(mball_obj):
    """Convert metaballs to a real mesh we can modify, remesh and decimate."""
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = mball_obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(eval_obj, depsgraph=dg)
    heart = bpy.data.objects.new("Heart", me)
    bpy.context.collection.objects.link(heart)
    bpy.data.objects.remove(mball_obj, do_unlink=True)
    return heart


def add_vessel(name, points, radii, resolution=8):
    """A tapering tube along a poly path — used for the great vessels, which are the single
    strongest 'this is a heart' cue. Built as a bevelled curve, then converted to mesh."""
    curve = bpy.data.curves.new(name + "Curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 4
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for i, p in enumerate(points):
        spline.points[i].co = (p[0], p[1], p[2], 1.0)
        spline.points[i].radius = radii[i]
    curve.bevel_depth = 1.0
    curve.bevel_resolution = resolution // 2
    curve.use_fill_caps = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    return obj


def build_vessels():
    """Aortic arch over the top (candy-cane, curving right-to-left), pulmonary trunk crossing
    IN FRONT of it, and the superior vena cava entering the upper right."""
    vessels = []
    # Aorta: rises from the centre, arches over to the left and descends behind.
    aorta_pts = [(0.2, 1.4, 0.4), (0.3, 3.2, 0.6), (0.0, 4.6, 0.2),
                 (-1.6, 5.2, -0.4), (-2.6, 4.4, -1.2), (-2.6, 2.6, -1.6), (-2.5, 0.6, -1.8)]
    aorta_r = [1.35, 1.25, 1.2, 1.15, 1.1, 1.05, 1.0]
    vessels.append(add_vessel("Aorta", aorta_pts, aorta_r))
    # Pulmonary trunk: leaves the right ventricle and crosses in FRONT of the aorta (+z),
    # then bifurcates left/right. This crossing is the anatomical tell.
    pt_pts = [(0.9, 0.9, 1.6), (0.4, 2.4, 1.7), (-0.4, 3.5, 1.3), (-1.7, 4.0, 0.6)]
    pt_r = [1.2, 1.15, 1.05, 0.9]
    vessels.append(add_vessel("PulmonaryTrunk", pt_pts, pt_r))
    # Superior vena cava: descends into the right atrium.
    svc_pts = [(2.3, 4.6, -0.2), (2.2, 3.0, -0.1), (2.1, 1.7, 0.0)]
    svc_r = [0.95, 0.95, 1.0]
    vessels.append(add_vessel("SVC", svc_pts, svc_r))
    return vessels


def join_and_finalize(heart, vessels):
    """Join everything, remesh for an even surface, then decimate to the triangle budget."""
    for v in vessels:
        bpy.ops.object.select_all(action="DESELECT")
        v.select_set(True)
        bpy.context.view_layer.objects.active = v
        bpy.ops.object.convert(target="MESH")
        print(f"[heart] vessel {v.name}: {len(v.data.polygons)} faces")

    bpy.ops.object.select_all(action="DESELECT")
    heart.select_set(True)
    for v in vessels:
        v.select_set(True)
    bpy.context.view_layer.objects.active = heart
    bpy.ops.object.join()

    # Voxel remesh unifies the joined pieces into one continuous watertight surface —
    # without it the vessels read as tubes stuck onto a lump.
    rm = heart.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 0.07
    rm.use_smooth_shade = True
    bpy.context.view_layer.objects.active = heart
    bpy.ops.object.modifier_apply(modifier=rm.name)

    tris = sum((len(p.vertices) - 2) for p in heart.data.polygons)
    print(f"[heart] after remesh: {tris} faces")

    # Decimate to the budget declared in BUILD-NOTES section 12.5.
    if tris > TRI_BUDGET:
        dec = heart.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = min(1.0, TRI_BUDGET / max(1, tris))
        bpy.ops.object.modifier_apply(modifier=dec.name)
        after = sum((len(p.vertices) - 2) for p in heart.data.polygons)
        print(f"[heart] after decimate: {after} triangles")

    # Smooth shading with an angle split keeps the vessels crisp where they meet the body.
    for poly in heart.data.polygons:
        poly.use_smooth = True
    return heart


def place_anatomically(heart):
    """Scale cm -> scene units and apply the real position and tilt from the reference:
    centred near (+9, -16, +4) cm with the apex pointing down-forward-left at ~45deg."""
    CM = 0.01
    heart.rotation_euler = (math.radians(-18.0), math.radians(12.0), math.radians(38.0))
    heart.location = (9.0 * CM, -16.0 * CM, 4.0 * CM)
    heart.scale = (CM, CM, CM)
    bpy.context.view_layer.objects.active = heart
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return heart


def export(heart):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(os.path.join(OUT_DIR, "heart.glb"))
    bpy.ops.object.select_all(action="DESELECT")
    heart.select_set(True)
    bpy.context.view_layer.objects.active = heart
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=False,
        export_materials="NONE",
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
    )
    size = os.path.getsize(out)
    print(f"[heart] EXPORTED {out} ({size} bytes, {len(heart.data.polygons)} faces)")
    return out


def main():
    clear_scene()
    mball = build_heart()
    bpy.context.view_layer.update()
    heart = metaball_to_mesh(mball)
    vessels = build_vessels()
    heart = join_and_finalize(heart, vessels)
    heart = place_anatomically(heart)
    export(heart)


if __name__ == "__main__":
    main()
