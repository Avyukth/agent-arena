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
# Blender runs this script by path, so its directory is not importable by default. bp3d_register
# lives beside it and is imported lazily when a recipe pulls in a BodyParts3D .obj.
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def load_recipe(organ):
    path = os.path.join(RECIPE_DIR, f"{organ}.json")
    if not os.path.exists(path):
        raise SystemExit(f"[convert] no recipe at {path}")
    return json.load(open(path))


# The Z-Anatomy -> HRA registration, imported rather than restated: z_register.py derived it by
# least squares over eleven paired organs and is the single place allowed to know the number.
# Loaded by path because tools/blender is not a package.
def _load_z_origin():
    path = os.path.join(HERE, "z_register.py")
    ns = {}
    with open(path) as fh:
        for line in fh:
            if line.startswith("Z_ORIGIN_IN_HRA"):
                exec(line, ns)
                return tuple(ns["Z_ORIGIN_IN_HRA"])
    raise SystemExit("[convert] z_register.py has no Z_ORIGIN_IN_HRA")


Z_ORIGIN_IN_HRA = _load_z_origin()


def is_z_source(src):
    """Sources living under refmodels/z/ are Z-Anatomy extracts and need registering."""
    return src.replace("\\", "/").startswith("z/")


def register_z(objs):
    """Translate freshly imported Z-Anatomy objects into the HRA body frame.

    A pure translation: z_register.py showed the scale (0.994) and rotation (4.5 deg) a free
    7-DOF fit asks for are both noise, and that of the three translation components only the
    vertical one is measured. Applied to the object transform, before any join or decimate.
    """
    dx, dy, dz = Z_ORIGIN_IN_HRA
    # ROOTS ONLY. A child's transform -f is relative to its parent, so shifting both moves the
    # child twice. Z-Anatomy does parent some structures to their neighbours -- four of the 158
    # lymphoid objects are nodes parented to other nodes -- and shifting all of them threw those
    # four an extra 79 cm, stretching the immune group's reported depth from 19.6 cm to 144 cm.
    # skeleton, hands and lungs have no parenting at all, which is why this stayed hidden.
    roots = [o for o in objs if o.parent is None or o.parent not in objs]
    for o in roots:
        o.location = (o.location[0] + dx, o.location[1] + dy, o.location[2] + dz)
    return len(roots)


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

    BP3D .obj files MUST go through bp3d_register.import_bp3d: millimetres to metres plus the
    measured origin, with Blender's Y-up OBJ rotation disabled. Importing one with plain
    obj_import leaves it at raw millimetre coordinates -- the organ lands a kilometre off-body
    and stretches the whole mesh's bounding box -- and Blender's default axis conversion also
    rotates it 90 degrees into the wrong compartment. Do not inline a transform here; the
    registration lives in one place so no caller has to nudge an organ by hand.

    The object is named for the file's stem because BP3D OBJs carry no part names, and the
    recipes' colour rules match on that stem.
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


def bbox_center(o):
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        lo = [min(lo[i], w[i]) for i in range(3)]
        hi = [max(hi[i], w[i]) for i in range(3)]
    from mathutils import Vector
    return Vector(((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5))


def aabb_axis(world_pts):
    """Unit vector along the longest world-space AABB edge of a point cloud."""
    from mathutils import Vector
    lo = Vector(world_pts[0])
    hi = Vector(world_pts[0])
    for w in world_pts:
        lo.x, lo.y, lo.z = min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)
        hi.x, hi.y, hi.z = max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)
    d = hi - lo
    if d.x >= d.y and d.x >= d.z:
        return Vector((1.0, 0.0, 0.0))
    if d.y >= d.z:
        return Vector((0.0, 1.0, 0.0))
    return Vector((0.0, 0.0, 1.0))


def chain_scale(base, i, n, spec):
    """Per-copy scale from the chain index. No RNG — check.mjs requires determinism."""
    along = spec.get("scale_along")
    alt = float(spec.get("scale_alt", 0.0))
    t = 0.0 if n <= 1 else i / (n - 1)
    s = base
    if along and len(along) >= 2:
        s *= (1.0 - t) * float(along[0]) + t * float(along[1])
    if alt:
        s *= (1.0 + alt) if (i % 2 == 0) else (1.0 - alt)
    return s


def bunch_offset(direction, i, bunch):
    """Two staggered rows beside the chain axis, driven by index. Units metres."""
    from mathutils import Vector
    if bunch <= 0:
        return Vector((0.0, 0.0, 0.0))
    up = Vector((0.0, 0.0, 1.0))
    if direction is None:
        side, lift = Vector((1.0, 0.0, 0.0)), up
    else:
        side = direction.cross(up)
        side = Vector((1.0, 0.0, 0.0)) if side.length < 1e-6 else side.normalized()
        lift = direction.cross(side)
        lift = up if lift.length < 1e-6 else lift.normalized()
    row = 1.0 if (i % 2 == 0) else -1.0
    stack = 1.0 if ((i // 2) % 2 == 0) else -0.45
    return bunch * row * side + bunch * 0.4 * stack * lift


def apply_scatter(meshes, spec):
    """Optional recipe.scatter: duplicate a named part along deterministic chains.

    Used when HRA ships one lymph node but the page needs beaded chains (cervical,
    axillary, mesenteric, inguinal) so spleen + thymus + nodes read as one system.
    Copies are authored in the HRA body frame (they have no registration of their
    own). Size and bunch offsets come from the chain index, never from RNG.
    Absent from a recipe, this is a no-op.
    """
    from mathutils import Matrix, Vector
    match = spec["match"].lower()
    templates = [o for o in meshes if match in o.name.lower()]
    if not templates:
        print(f"[convert] scatter: no mesh matching '{spec['match']}'")
        return meshes
    cap = spec.get("template_tris")
    scale = float(spec.get("scale", 1.0))
    keep = spec.get("keep_template", True)
    orient = spec.get("orient", "none")
    bunch = float(spec.get("bunch", 0.0))
    pts = []
    for ch in spec.get("chains", []):
        a, b, n = Vector(ch["from"]), Vector(ch["to"]), int(ch["n"])
        direction = b - a
        direction = direction.normalized() if direction.length > 1e-8 else None
        for i in range(n):
            t = 0.0 if n == 1 else i / (n - 1)
            pts.append((a.lerp(b, t), direction, i, n))
    for p in spec.get("copies", []):
        pts.append((Vector(p), None, 0, 1))
    extras = []
    for tmpl in templates:
        if cap and tris(tmpl) > cap:
            bpy.ops.object.select_all(action="DESELECT")
            tmpl.select_set(True)
            bpy.context.view_layer.objects.active = tmpl
            dec = tmpl.modifiers.new("Decimate", "DECIMATE")
            dec.decimate_type = "COLLAPSE"
            dec.ratio = cap / max(1, tris(tmpl))
            bpy.ops.object.modifier_apply(modifier=dec.name)
            print(f"[convert] scatter: template {tmpl.name} -> {tris(tmpl)} tris")
        ctr = bbox_center(tmpl)
        world = [tmpl.matrix_world @ v.co for v in tmpl.data.vertices]
        src_axis = aabb_axis(world)
        for i, (dest, direction, ci, cn) in enumerate(pts):
            new = tmpl.copy()
            new.data = tmpl.data.copy()
            bpy.context.collection.objects.link(new)
            new.name = f"{tmpl.name}_n{i:03d}"
            new.matrix_world = Matrix.Identity(4)
            R = Matrix.Identity(3)
            if orient == "chain" and direction is not None:
                R = src_axis.rotation_difference(direction).to_matrix()
            s = chain_scale(scale, ci, cn, spec)
            dest = dest + bunch_offset(direction, ci, bunch)
            for vi, v in enumerate(new.data.vertices):
                v.co = dest + s * (R @ (world[vi] - ctr))
            new.data.update()
            extras.append(new)
    print(f"[convert] scatter: {len(templates)} template(s) x {len(pts)} sites = {len(extras)} copies"
          f" scale={scale} bunch={bunch} keep_template={keep} orient={orient}")
    if not keep:
        remaining = [o for o in meshes if o not in templates]
        for tmpl in templates:
            bpy.data.objects.remove(tmpl, do_unlink=True)
        meshes = remaining
    return meshes + extras


def cap_groups(meshes, caps):
    """Optional recipe.cap: [{match, tris}] group ceilings before the join.

    A global decimate spends budget on triangle mass. Capping a large part (spleen)
    first leaves small repeated parts (lymph-node copies) enough triangles to read.
    """
    for spec in caps:
        match = spec["match"].lower()
        limit = int(spec["tris"])
        group = [o for o in meshes if match in o.name.lower()]
        if not group:
            continue
        total = sum(tris(o) for o in group)
        if total <= limit:
            continue
        ratio = limit / max(1, total)
        for o in group:
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            dec = o.modifiers.new("Decimate", "DECIMATE")
            dec.decimate_type = "COLLAPSE"
            dec.ratio = ratio
            bpy.ops.object.modifier_apply(modifier=dec.name)
        print(f"[convert] cap '{spec['match']}': {total} -> {sum(tris(o) for o in group)} tris")
    return meshes


def weld_groups(meshes, specs):
    """Join and merge-by-distance a named group so unfused HRA surface patches
    become a closed shell. Recalc outward normals while the group is still
    isolated. dist is metres (0.0005 = 0.5 mm)."""
    import bmesh
    for spec in specs:
        match = spec["match"].lower()
        dist = float(spec.get("dist", 0.0005))
        group = [o for o in meshes if match in o.name.lower()]
        if len(group) < 2:
            continue
        keep = [o for o in meshes if o not in group]
        bpy.ops.object.select_all(action="DESELECT")
        for o in group:
            o.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        bpy.ops.object.mode_set(mode="EDIT")
        bm = bmesh.from_edit_mesh(obj.data)
        before = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=dist)
        bmesh.update_edit_mesh(obj.data)
        after = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        print(f"[convert] weld '{spec['match']}' dist={dist}: boundary {before} -> {after}, "
              f"{tris(obj)} tris")
        meshes = keep + [obj]
    return meshes


def make_tubes(meshes, tubes):
    """Optional recipe.tubes: cheap authored polylines with a circular bevel.

    Used for the thoracic duct / right lymphatic duct — there is no HRA vessel
    mesh for them. Deterministic. Radius in metres.
    """
    from mathutils import Vector
    extras = []
    for spec in tubes:
        name = spec["name"]
        pts = [Vector(p) for p in spec["points"]]
        if len(pts) < 2:
            continue
        radius = float(spec.get("radius", 0.002))
        segs = int(spec.get("segs", 8))
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.resolution_u = 4
        curve.bevel_depth = radius
        curve.bevel_resolution = max(0, (segs // 4) - 1)
        curve.fill_mode = "FULL"
        spline = curve.splines.new("NURBS")
        spline.points.add(len(pts) - 1)
        spline.use_endpoint_u = True
        spline.order_u = min(4, len(pts))
        for i, p in enumerate(pts):
            spline.points[i].co = (p.x, p.y, p.z, 1.0)
        obj = bpy.data.objects.new(name, curve)
        bpy.context.collection.objects.link(obj)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target="MESH")
        obj = bpy.context.view_layer.objects.active
        extras.append(obj)
        print(f"[convert] tube {name}: {tris(obj)} tris radius={radius}")
    return meshes + extras


def join_meshes(meshes):
    """Join a list of mesh objects into the first one and return it."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def decimate_to(obj, budget, label):
    """Collapse-decimate one object to a triangle budget. Collapse preserves the silhouette
    better than un-subdivide, and the silhouette is what carries recognition."""
    before = tris(obj)
    if before <= budget:
        print(f"[convert] {label}: {before} tris (under budget {budget})")
        return before
    dec = obj.modifiers.new("Decimate", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = min(1.0, budget / max(1, before))
    # modifier_apply acts on the ACTIVE object, and it must also be selected.
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=dec.name)
    print(f"[convert] {label}: decimated {before} -> {tris(obj)} tris")
    return tris(obj)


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
    budget = r.get("budget")
    # "source_budgets" gives each source model its own triangle allowance, applied BEFORE the
    # join. Without it a single global decimate spends the budget wherever the triangles already
    # are, and the anatomically interesting part starves: the 385k-triangle brain swallows the
    # spinal cord, and the liver swallows the 400-triangle gallbladder. Recipes that set this
    # usually omit "budget" entirely, because the per-source allowances already sum to the total.
    source_budgets = r.get("source_budgets")
    if source_budgets and len(source_budgets) != len(srcs):
        raise SystemExit(f"[convert] {organ}: source_budgets has {len(source_budgets)} entries "
                         f"for {len(srcs)} sources")
    rules = [tuple(c) for c in r["colors"]]

    clear()
    groups = []            # one list of meshes per source, so each can be decimated separately
    for s in srcs:
        before = set(bpy.context.scene.objects)
        import_any(os.path.join(REF_DIR, s))
        fresh = [o for o in bpy.context.scene.objects
                 if o.type == "MESH" and o not in before]
        # Z-Anatomy ships its own frame, origin at the feet, 79.1 cm below HRA's mid-body
        # origin. Every other source is already in the HRA frame, so a Z source has to be
        # registered on the way in or the organ lands three-quarters of a metre too high --
        # which is exactly what happened to skeleton, hands and lungs when they were promoted
        # before z_register.py existed. Doing it HERE rather than per recipe means the next
        # person to add a Z source cannot forget.
        if is_z_source(s):
            n_roots = register_z(fresh)
            note = "" if n_roots == len(fresh) else f" ({len(fresh) - n_roots} parented, moved with their parents)"
            print(f"[convert] {organ}: registered {n_roots}/{len(fresh)} root parts from {s} "
                  f"into the HRA frame {tuple(round(v, 4) for v in Z_ORIGIN_IN_HRA)}{note}")
        groups.append(fresh)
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
    groups = [[o for o in g if o in meshes] for g in groups]
    if not meshes:
        print(f"[convert] {organ}: NO PARTS SELECTED"); return
    print(f"[convert] {organ}: selected {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")

    if r.get("scatter"):
        meshes = apply_scatter(meshes, r["scatter"])
        print(f"[convert] {organ}: after scatter {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")

    if r.get("tubes"):
        meshes = make_tubes(meshes, r["tubes"])
        print(f"[convert] {organ}: after tubes {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")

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

    # Weld after colour so per-part vertex colours (hilum vs capsule) survive the join.
    if r.get("weld"):
        meshes = weld_groups(meshes, r["weld"])
        print(f"[convert] {organ}: after weld {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")

    if r.get("cap"):
        meshes = cap_groups(meshes, r["cap"])
        print(f"[convert] {organ}: after cap {len(meshes)} parts, {sum(tris(o) for o in meshes)} tris")

    # Per-source decimation, BEFORE the join. Once joined there is no way to tell the brain's
    # triangles from the cord's, so a global decimate can only spend proportionally and the
    # smaller structure disappears.
    if source_budgets:
        for src, group, cap in zip(srcs, groups, source_budgets):
            live = [o for o in group if o.name in bpy.data.objects]
            if not live:
                continue
            merged = join_meshes(live)
            got = decimate_to(merged, cap, f"{organ}:{os.path.basename(src)}")
            meshes = [o for o in meshes if o in live and o is merged] + \
                     [o for o in meshes if o not in live]
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    before = tris(obj)

    if budget and before > budget:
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
