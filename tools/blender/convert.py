# convert.py — turn a real anatomical reference model into a web-budget organ for the page.
#
# WHY THIS REPLACES THE PROCEDURAL SCRIPTS: hand-placed metaballs and lofted primitives cannot
# produce anatomy. Fifteen organs were built that way and essentially all of them failed the
# naming test. The reference models are sculpted from NLM Visible Human cryosection data and are
# split into named anatomical submeshes, so the geometry is real and the parts arrive already
# separated for per-part colouring.
#
# Run one recipe:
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
if HERE not in sys.path:
    sys.path.insert(0, HERE)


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
    """HRA ships glTF; BodyParts3D (the gap-filler for parts HRA lacks) ships Wavefront OBJ.

    BP3D .obj files MUST go through bp3d_register.import_bp3d: millimetres → metres plus the
    measured origin, with Blender's Y-up OBJ rotation disabled. Default obj_import rotates
    the mesh 90° and the organ lands in the wrong compartment. Do not inline a transform here.
    """
    path = os.path.abspath(path)
    if path.lower().endswith(".obj"):
        from bp3d_register import import_bp3d
        stem = os.path.splitext(os.path.basename(path))[0]
        obj = import_bp3d([path], name=stem)
        if obj is not None:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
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


def filter_meshes(meshes, inc, exc):
    if inc:
        meshes = [o for o in meshes if any(p in o.name.lower() for p in inc)]
    if exc:
        meshes = [o for o in meshes if not any(p in o.name.lower() for p in exc)]
    return meshes


def paint(meshes, rules, mat):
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
    return tally


def join_meshes(meshes):
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def decimate_to(obj, budget, label):
    before = tris(obj)
    if before <= budget:
        print(f"[convert] {label}: {before} tris (under budget {budget})")
        return before
    dec = obj.modifiers.new("Decimate", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = min(1.0, budget / max(1, before))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=dec.name)
    print(f"[convert] {label}: decimated {before} -> {tris(obj)} tris")
    return tris(obj)


def bbox_report(obj, label):
    from mathutils import Vector
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        lo.x, lo.y, lo.z = min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)
        hi.x, hi.y, hi.z = max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)
    ctr = (lo + hi) * 0.5
    print(f"[convert] {label} ctr=({ctr.x:.3f},{ctr.y:.3f},{ctr.z:.3f}) "
          f"lo=({lo.x:.3f},{lo.y:.3f},{lo.z:.3f}) hi=({hi.x:.3f},{hi.y:.3f},{hi.z:.3f})")
    return lo, hi, ctr


def build(organ):
    r = load_recipe(organ)
    # "src" may be one filename or a list. Several organs on the page are anatomically more than
    # one reference model -- digestive is small plus large intestine, nervous is brain plus cord,
    # immune is spleen plus thymus plus nodes -- and because every HRA model is registered to the
    # same body frame, importing them together already places them correctly relative to one
    # another. No repositioning required, and none should be added.
    srcs = r["src"] if isinstance(r["src"], list) else [r["src"]]
    budget = r.get("budget", 9000)
    source_budgets = r.get("source_budgets")
    rules = [tuple(c) for c in r["colors"]]
    inc, exc = r.get("include"), r.get("exclude", [])

    clear()
    mat = bpy.data.materials.new(f"{organ}_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45

    # Import each source on its own so we can optionally decimate each to its own budget
    # before joining (trap: a global decimate spends the budget where the triangles already
    # are — 340k of gyri would starve a 16k cord).
    groups = []
    for s in srcs:
        existing = set(bpy.context.scene.objects)
        import_any(os.path.join(REF_DIR, s))
        group = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in existing]
        print(f"[convert] {organ}/{s}: imported {len(group)} parts, {sum(tris(o) for o in group)} tris")
        groups.append((s, group))

    if source_budgets:
        if len(source_budgets) != len(srcs):
            raise SystemExit("[convert] source_budgets length must match src list")
        pieces = []
        for (s, group), sb in zip(groups, source_budgets):
            meshes = filter_meshes(group, inc, exc)
            drop = [o for o in group if o not in meshes]
            for o in drop:
                bpy.data.objects.remove(o, do_unlink=True)
            if not meshes:
                print(f"[convert] {organ}/{s}: NO PARTS SELECTED")
                continue
            print(f"[convert] {organ}/{s}: selected {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")
            tally = paint(meshes, rules, mat)
            print(f"[convert] {organ}/{s}: colours {tally}")
            obj = join_meshes(meshes)
            obj.name = os.path.splitext(os.path.basename(s))[0]
            bbox_report(obj, obj.name)
            decimate_to(obj, sb, obj.name)
            pieces.append(obj)
        if not pieces:
            print(f"[convert] {organ}: NO PARTS SELECTED")
            return
        obj = join_meshes(pieces) if len(pieces) > 1 else pieces[0]
        bbox_report(obj, f"{organ} JOINED")
    else:
        meshes = [o for _, g in groups for o in g]
        print(f"[convert] {organ}: imported {len(meshes)} parts from {len(srcs)} model(s), "
              f"{sum(tris(o) for o in meshes)} tris")
        meshes = filter_meshes(meshes, inc, exc)
        drop = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in meshes]
        for o in drop:
            bpy.data.objects.remove(o, do_unlink=True)
        if not meshes:
            print(f"[convert] {organ}: NO PARTS SELECTED")
            return
        print(f"[convert] {organ}: selected {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")
        tally = paint(meshes, rules, mat)
        print(f"[convert] {organ}: colours {tally}")
        obj = join_meshes(meshes)
        before = tris(obj)
        if before > budget:
            decimate_to(obj, budget, organ)

    obj.name = organ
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
