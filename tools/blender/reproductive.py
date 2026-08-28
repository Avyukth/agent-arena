# reproductive.py — male reproductive tract from BodyParts3D, registered into the HRA frame.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/reproductive.py
#
# WHY THIS FILE EXISTS. convert.py's OBJ import uses Blender's default axis conversion
# (Wavefront-as-Y-up). That silently rotates every BP3D organ 90°. The registration that
# landed in bp3d_register.py is translation-only and identity rotation — but only if you
# import with forward_axis="Y", up_axis="Z". This script is the reproductive builder
# because it must call that importer; it does not invent a transform.
#
# WHAT IS IN IT. The HRA male prostate model has no testes. BodyParts3D has the full tract
# on one cadaver (testes, epididymides, deferent ducts, seminal vesicles, prostate). Using
# that whole tract keeps the ducts connected. Mixing HRA prostate with BP3D ducts leaves a
# gap — the ducts aim at the other cadaver's prostate. The bladder is omitted on purpose:
# the previous placeholder read as "bladder".
#
# TRUST. Residuals across the fit are ~3.5 cm RMS (two cadavers). About a centimetre of
# interpenetration with the HRA bladder/rectum is expected and is not corrected.
import contextlib
import io
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# bp3d_register.py calls main() at import time; swallow the usage print.
with contextlib.redirect_stdout(io.StringIO()):
    from bp3d_register import import_bp3d

BP3D_DIR = os.path.expanduser(
    "~/Documents/Projects/Rust/mouchak/harness-exploration/anatomy/refmodels/bp3d")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")

# FMA ids from isa_element_parts.txt. Left/right pairs share a colour.
# Saturated, not dusty: the Atelier reference is glossy and the muted palette was a miss.
GROUPS = [
    ("testis",          ["FJ3138", "FJ3142"], "#E08A70"),  # left, right
    ("epididymis",      ["FJ3136", "FJ3141"], "#C45A62"),
    ("deferent_duct",   ["FJ3135", "FJ3140"], "#F0D9B8"),
    ("seminal_vesicle", ["FJ3137", "FJ3143"], "#E0A848"),
    ("prostate",        ["FJ3139"],           "#C44A52"),
]


def hex_to_linear(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.objects, bpy.data.materials):
        for item in list(block):
            try:
                block.remove(item)
            except Exception:
                pass


def paint(obj, hexcolor, mat):
    rgba = hex_to_linear(hexcolor)
    for existing in list(obj.data.color_attributes):
        obj.data.color_attributes.remove(existing)
    layer = obj.data.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
    for i in range(len(layer.data)):
        layer.data[i].color = rgba
    obj.data.color_attributes.active_color_index = 0
    obj.data.color_attributes.render_color_index = 0
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def apply_tf(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def bbox_report(obj, label):
    from mathutils import Vector
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        lo.x, lo.y, lo.z = min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)
        hi.x, hi.y, hi.z = max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)
    ctr = (lo + hi) * 0.5
    print(f"[reproductive] {label} ctr=({ctr.x:.3f},{ctr.y:.3f},{ctr.z:.3f}) "
          f"lo=({lo.x:.3f},{lo.y:.3f},{lo.z:.3f}) hi=({hi.x:.3f},{hi.y:.3f},{hi.z:.3f}) "
          f"tris={tris(obj)}")


def main():
    clear()
    mat = bpy.data.materials.new("reproductive_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45

    pieces = []
    for name, ids, color in GROUPS:
        paths = [os.path.join(BP3D_DIR, i + ".obj") for i in ids]
        missing = [p for p in paths if not os.path.exists(p)]
        if missing:
            raise SystemExit(f"[reproductive] missing {missing}")
        obj = import_bp3d(paths, name=name)
        apply_tf(obj)
        paint(obj, color, mat)
        bbox_report(obj, name)
        pieces.append(obj)

    bpy.ops.object.select_all(action="DESELECT")
    for o in pieces:
        o.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    if len(pieces) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = "reproductive"
    for poly in obj.data.polygons:
        poly.use_smooth = True
    # 3962 tris at source — well under budget. Do not decimate: the ducts are already thin.
    bbox_report(obj, "JOINED")

    out = os.path.abspath(os.path.join(OUT_DIR, "reproductive.glb"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=False,
        export_vertex_color="MATERIAL",
        export_materials="EXPORT",
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
        export_draco_color_quantization=10,
    )
    print(f"[reproductive] EXPORTED {out} ({os.path.getsize(out)} bytes, {tris(obj)} tris)")


if __name__ == "__main__":
    main()
