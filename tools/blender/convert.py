# convert.py — turn a real anatomical reference model into a web-budget organ for the page.
#
# WHY THIS REPLACES THE PROCEDURAL SCRIPTS: hand-placed metaballs and lofted primitives cannot
# produce anatomy. Fifteen organs were built that way and essentially all of them failed the
# naming test. The reference models are sculpted from NLM Visible Human cryosection data and are
# split into named anatomical submeshes, so the geometry is real and the parts arrive already
# separated for per-part colouring.
#
# Run one recipe from organs.json:
#   Blender --background --python tools/blender/convert.py -- <organ> [out_dir] [refmodel_dir]
#
# Pipeline: import -> select parts -> bake per-part vertex colour -> join -> decimate to budget
#           -> smooth -> Draco glTF out.
#
# The vertex-colour bake happens BEFORE the join, because after joining, part identity is gone.
# That ordering is the whole trick, and getting it backwards yields a single flat blob.
import bpy, sys, os, json

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ORGAN = argv[0]
OUT_DIR = argv[1] if len(argv) > 1 else "assets/organs"
REF_DIR = argv[2] if len(argv) > 2 else os.path.expanduser(
    "~/Documents/Projects/Rust/mouchak/harness-exploration/anatomy/refmodels")

HERE = os.path.dirname(os.path.abspath(__file__))
# One recipe file per organ, not one shared file. Several agents build organs in parallel and a
# single organs.json made every one of them edit the same file; per-organ files remove the
# merge conflict entirely.
RECIPE_DIR = os.path.join(HERE, "recipes")


def load_recipe(organ):
    path = os.path.join(RECIPE_DIR, f"{organ}.json")
    if not os.path.exists(path):
        raise SystemExit(f"[convert] no recipe at {path}")
    return json.load(open(path))


def hex_to_linear(h):
    """glTF vertex colours are linear; the recipe hexes are sRGB as an artist would pick them."""
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def import_any(path):
    """HRA ships glTF; BodyParts3D (the gap-filler for parts HRA lacks) ships Wavefront OBJ."""
    path = os.path.abspath(path)
    if path.lower().endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=path)
        # BodyParts3D OBJs name every object "mesh"/the filename, which loses the part identity
        # the colour rules key off. Stamp the file's stem so recipes can still match on it.
        stem = os.path.splitext(os.path.basename(path))[0]
        for o in bpy.context.selected_objects:
            o.name = stem
    else:
        bpy.ops.import_scene.gltf(filepath=path)


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.objects, bpy.data.materials):
        for item in list(block):
            try:
                block.remove(item)
            except Exception:
                pass


def pick_color(name, rules):
    low = name.lower()
    for pattern, hexcolor in rules:
        if pattern != "default" and pattern in low:
            return hexcolor
    for pattern, hexcolor in rules:
        if pattern == "default":
            return hexcolor
    return "#cccccc"


def build(organ):
    r = load_recipe(organ)
    # "src" may be one filename or a list. Several organs on the page are anatomically more than
    # one reference model -- digestive is small plus large intestine, nervous is brain plus cord,
    # immune is spleen plus thymus plus nodes -- and because every HRA model is registered to the
    # same body frame, importing them together already places them correctly relative to one
    # another. No repositioning required, and none should be added.
    srcs = r["src"] if isinstance(r["src"], list) else [r["src"]]
    budget = r.get("budget", 9000)
    rules = [tuple(c) for c in r["colors"]]

    clear()
    for s in srcs:
        import_any(os.path.join(REF_DIR, s))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    print(f"[convert] {organ}: imported {len(meshes)} parts from {len(srcs)} model(s), "
          f"{sum(tris(o) for o in meshes)} tris")

    inc, exc = r.get("include"), r.get("exclude", [])
    if inc:
        meshes = [o for o in meshes if any(p in o.name.lower() for p in inc)]
    if exc:
        meshes = [o for o in meshes if not any(p in o.name.lower() for p in exc)]
    drop = [o for o in bpy.context.scene.objects
            if o.type == "MESH" and o not in meshes]
    for o in drop:
        bpy.data.objects.remove(o, do_unlink=True)
    if not meshes:
        print(f"[convert] {organ}: NO PARTS SELECTED"); return
    print(f"[convert] {organ}: selected {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")

    # One shared material that reads the vertex-colour layer. Every part gets the same material;
    # the colour variation rides in the mesh data, so the whole organ stays a single draw call.
    mat = bpy.data.materials.new(f"{organ}_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42   # satin, not chalk and not plastic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45

    tally = {}
    for o in meshes:
        col = pick_color(o.name, rules)
        tally[col] = tally.get(col, 0) + 1
        rgba = hex_to_linear(col)
        # The reference models ship their own (all-white) colour attribute. Leaving it in place
        # makes ours a second layer, and the glTF exporter then writes the wrong one as COLOR_0 --
        # the whole organ exports white. Strip first, then create ours as the active/render layer.
        for existing in list(o.data.color_attributes):
            o.data.color_attributes.remove(existing)
        layer = o.data.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        for i in range(len(layer.data)):
            layer.data[i].color = rgba
        o.data.color_attributes.active_color_index = 0
        o.data.color_attributes.render_color_index = 0
        o.data.materials.clear()
        o.data.materials.append(mat)
    print(f"[convert] {organ}: colours {tally}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    before = tris(obj)

    if before > budget:
        dec = obj.modifiers.new("Decimate", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = min(1.0, budget / max(1, before))
        bpy.ops.object.modifier_apply(modifier=dec.name)
        print(f"[convert] {organ}: decimated {before} -> {tris(obj)} tris")

    for poly in obj.data.polygons:
        poly.use_smooth = True

    out = os.path.abspath(os.path.join(OUT_DIR, f"{organ}.glb"))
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
    print(f"[convert] {organ}: EXPORTED {out} ({os.path.getsize(out)} bytes, {tris(obj)} tris)")


build(ORGAN)
