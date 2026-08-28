# _bonekit.py — shared primitives for the skeletal organs (skeleton / hands).
#
# Not a Blender entry point: skeleton.py and hands.py load it by path so the two scripts
# agree on the body frame, the bone-tube construction and the export settings.
#
# FRAME. The anatomy reference works in centimetres with +x = anatomical LEFT,
# +y = superior, +z = anterior. Blender is Z-up and the glTF exporter's `export_yup`
# maps blender (x, y, z) -> gltf (x, z, -y). So to land in glTF with y up and z forward
# we must AUTHOR in Blender as (x, -z, y). That is what B() does; everything else in
# these scripts speaks the reference frame.
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Quaternion

CM = 0.01  # scene units per centimetre (BUILD-NOTES 12.2)
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")

# --- MATERIAL ZONES ---------------------------------------------------------------------------
# The Anatomy Atelier reference carries four distinct materials inside ONE organ, and that
# separation is most of why the shape reads. A single flat colour is what makes an organ a blob.
#
# Colour is shipped as a COLOR_0 vertex attribute, not as several materials, because several
# materials means several glTF primitives means several draw calls — and BUILD-NOTES 12.5 gives
# the whole body 14. One primitive, one draw call, four material zones. The frozen builder
# contract (12.9) already specifies `vertexColors` on the shared tissue material, which is
# exactly the flag this needs; baseColorFactor ships white so COLOR_0 carries all the colour.
BONE = "#EAE3D0"        # cortical bone, ivory (ANATOMY-REFERENCE section 7)
CARTILAGE = "#DCE3DE"   # costal and articular cartilage, pale blue-white (section 7)
DISC = "#BEB4A0"        # intervertebral disc spaces (section 7, taken a shade
                        # darker so the vertebra-disc alternation actually reads)
RECESS = "#D6C9AE"      # warmer bone in joint sockets and cancellous ends
SKIN_TAN = "#D9A886"    # body envelope (section 11)


def srgb_to_linear(c):
    """glTF COLOR_0 and baseColorFactor are LINEAR; the reference's hex values are sRGB.
    Writing sRGB numbers straight into either ships an organ noticeably too light."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (alpha,)


def B(x, y, z):
    """Reference body frame (cm) -> Blender Z-up (cm)."""
    return Vector((x, -z, y))


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.metaballs,
                  bpy.data.objects, bpy.data.materials):
        for item in list(block):
            block.remove(item)


def cone(bm, segments, r0, r1, depth, matrix):
    """bmesh cone/cylinder. Blender renamed diameter*->radius* around 3.0; support both."""
    kw = dict(cap_ends=True, cap_tris=False, segments=segments, depth=depth, matrix=matrix)
    try:
        return bmesh.ops.create_cone(bm, radius1=r0, radius2=r1, **kw)
    except TypeError:
        return bmesh.ops.create_cone(bm, diameter1=r0, diameter2=r1, **kw)


def seg(bm, p0, p1, r0, r1, segments=8):
    """A tapered cylinder between two REFERENCE-frame points. r0 sits at p0."""
    a, b = B(*p0), B(*p1)
    d = b - a
    length = d.length
    if length < 1e-6:
        return
    up = Vector((0.0, 0.0, 1.0))
    quat = up.rotation_difference(d.normalized())
    m = Matrix.Translation((a + b) * 0.5) @ quat.to_matrix().to_4x4()
    cone(bm, segments, r0, r1, length, m)


def ball(bm, p, r, subdivisions=1):
    """An icosphere at a reference-frame point — joint heads, carpals, condyles."""
    m = Matrix.Translation(B(*p))
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=r, matrix=m)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, diameter=r * 2.0, matrix=m)


def newell(points):
    """Polygon normal by Newell's method — works on the non-planar outlines these plates use."""
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(points)):
        a, b = points[i], points[(i + 1) % len(points)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-9 else Vector((0.0, 0.0, 1.0))


# NOTE: these two build their own back face and rim instead of calling bmesh.ops.solidify.
# solidify is the obvious way to do it and it is NOT reproducible: two runs of the same script
# gave the same vertex and face counts but a different ordering, so skeleton.glb came out four
# bytes different each build. Determinism is a hard constraint (BUILD-NOTES 12.7), and a
# difference that only shows up as a changed file hash is exactly the kind that hides.
def slab(bm, ref_points, thickness):
    """A flat plate from an authored outline. Sacrum, scapulae."""
    pts = [B(*p) for p in ref_points]
    off = newell(pts) * thickness
    front = [bm.verts.new(p) for p in pts]
    back = [bm.verts.new(p - off) for p in pts]
    m = len(pts)
    bm.faces.new(front)
    bm.faces.new(tuple(reversed(back)))
    for k in range(m):
        k2 = (k + 1) % m
        bm.faces.new((front[k2], front[k], back[k], back[k2]))


def strip_slab(bm, row_a, row_b, thickness):
    """A plate lofted between two authored edge curves, then given thickness. The iliac blade:
    lofting crest-to-arcuate-line is what makes it flare instead of reading as a flat fin."""
    a = [B(*p) for p in row_a]
    b = [B(*p) for p in row_b]
    n = Vector((0.0, 0.0, 0.0))
    for k in range(len(a) - 1):
        n += newell([a[k], a[k + 1], b[k + 1], b[k]])
    off = (n.normalized() if n.length > 1e-9 else Vector((0.0, 0.0, 1.0))) * thickness
    fa = [bm.verts.new(p) for p in a]
    fb = [bm.verts.new(p) for p in b]
    ba = [bm.verts.new(p - off) for p in a]
    bb = [bm.verts.new(p - off) for p in b]
    m = len(a)
    for k in range(m - 1):
        bm.faces.new((fa[k], fa[k + 1], fb[k + 1], fb[k]))       # outer surface
        bm.faces.new((ba[k], bb[k], bb[k + 1], ba[k + 1]))       # inner surface
        bm.faces.new((fa[k], ba[k], ba[k + 1], fa[k + 1]))       # rim along the crest
        bm.faces.new((fb[k], fb[k + 1], bb[k + 1], bb[k]))       # rim along the arcuate line
    bm.faces.new((fa[0], fb[0], bb[0], ba[0]))
    bm.faces.new((fa[m - 1], ba[m - 1], bb[m - 1], fb[m - 1]))


def bone_tube(name, ref_points, radii, sides=8, profile=None, twist_z_up=False, tilts=None):
    """A bevelled poly curve through reference-frame points with a per-point radius.

    This is the workhorse for every long bone, rib and cartilage bar: the radius list
    is what gives a bone its bulged ends and narrow shaft instead of reading as a pipe.
    The optional profile curve object swaps the round bevel for a flat oval — ribs need that.
    """
    curve = bpy.data.curves.new(name + "Curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 1
    spline = curve.splines.new("POLY")
    spline.points.add(len(ref_points) - 1)
    for i, p in enumerate(ref_points):
        v = B(*p)
        spline.points[i].co = (v.x, v.y, v.z, 1.0)
        spline.points[i].radius = radii[i]
        if tilts is not None:
            spline.points[i].tilt = tilts[i]
    if profile is not None:
        curve.bevel_mode = "OBJECT"
        curve.bevel_object = profile
    else:
        curve.bevel_depth = 1.0
        curve.bevel_resolution = max(0, sides // 4 - 1)
    if twist_z_up:
        curve.twist_mode = "Z_UP"
    curve.use_fill_caps = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    return obj


def oval_profile(name, half_thick, half_tall, points=6):
    """Closed flat-oval bevel profile — the rib cross-section (1 x 0.5 cm)."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    spline = curve.splines.new("POLY")
    spline.points.add(points - 1)
    for i in range(points):
        a = 2.0 * math.pi * i / points
        spline.points[i].co = (math.cos(a) * half_thick, math.sin(a) * half_tall, 0.0, 1.0)
    spline.use_cyclic_u = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    return obj


def zone_object(bm, name, hex_color, recalc=True):
    """Finish one material zone's bmesh into an object carrying that zone's colour."""
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    zone_material(obj, hex_color, name)
    return obj


def curves_to_mesh(objs):
    """Trap 2 from BUILD-NOTES 12.11: convert() silently no-ops unless SELECTED."""
    for o in objs:
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.convert(target="MESH")


def join_all(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    out = bpy.context.view_layer.objects.active
    out.name = name
    return out


def tri_count(obj):
    """Trap 3: budget in TRIANGLES. The exporter triangulates, quads ship as two."""
    return sum((len(p.vertices) - 2) for p in obj.data.polygons)


def enforce_budget(obj, budget, tag):
    tris = tri_count(obj)
    print(f"[{tag}] pre-budget triangles: {tris}")
    if tris > budget:
        dec = obj.modifiers.new("Decimate", "DECIMATE")
        ratio = min(1.0, budget / float(tris))
        dec.ratio = ratio
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=dec.name)
        print(f"[{tag}] decimated -> {tri_count(obj)} triangles (ratio {ratio:.3f})")
    return obj


def zone_material(obj, hex_color, name=None):
    """Tag an object with its material ZONE. These materials are scaffolding: bake_zone_colors
    reads them back into a vertex-colour attribute and then collapses them to one."""
    mat = bpy.data.materials.new(name or hex_color)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba(hex_color)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat


def matte_material(obj, name, roughness=0.68):
    """The single shipped material. Matte-to-satin, no clearcoat: the reference organs read as
    soft wax, and a glossy sheen makes them look like plastic toys. White base colour, because
    COLOR_0 carries every zone's actual colour."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        for slot, value in (("Roughness", roughness), ("Metallic", 0.0),
                            ("Specular IOR Level", 0.28), ("Coat Weight", 0.0)):
            if slot in bsdf.inputs:
                bsdf.inputs[slot].default_value = value
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat


def bake_zone_colors(obj, name, roughness=0.68, shade=None):
    """Fold the per-zone materials into a COLOR_0 attribute, then collapse to one material.

    `shade(vertex_index, co, normal) -> float` optionally multiplies each vertex — used to sink
    recesses a little darker, which is what makes a fold read as a fold rather than as a line.
    """
    me = obj.data
    zone = []
    for m in me.materials:
        c = (1.0, 1.0, 1.0, 1.0)
        if m and m.use_nodes:
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                c = tuple(b.inputs["Base Color"].default_value)
        zone.append(c)
    if not zone:
        zone = [(1.0, 1.0, 1.0, 1.0)]

    attr = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
    for poly in me.polygons:
        c = zone[poly.material_index] if poly.material_index < len(zone) else zone[0]
        for li in poly.loop_indices:
            k = 1.0
            if shade is not None:
                v = me.vertices[me.loops[li].vertex_index]
                k = shade(me.loops[li].vertex_index, v.co, v.normal)
            attr.data[li].color = (c[0] * k, c[1] * k, c[2] * k, 1.0)
    me.color_attributes.active_color = attr
    for prop in ("active_color_name", "default_color_name"):
        if hasattr(me.attributes, prop):
            setattr(me.attributes, prop, attr.name)

    # Report by ZONE, not by material slot: joining twenty rib objects gives twenty slots that
    # are all the same ivory, and a per-slot tally hides whether a zone landed at all.
    counts = {}
    for poly in me.polygons:
        base = me.materials[poly.material_index] if poly.material_index < len(me.materials) else None
        key = (base.name.split(".")[0] if base else "?")
        counts[key] = counts.get(key, 0) + 1
    total = max(1, sum(counts.values()))
    summary = ", ".join(f"{k} {100.0 * v / total:.0f}%"
                        for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    print(f"[{name}] material zones -> {summary}")

    matte_material(obj, name + "Tissue", roughness)
    return attr


def scale_to_scene(obj):
    """cm -> scene units, baked into the geometry (pitfall 10: never leave it on the object)."""
    obj.scale = (CM, CM, CM)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def smooth(obj, angle_deg=35.0):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_auto_smooth(angle=math.radians(angle_deg))


def export(obj, filename, tag):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(os.path.join(OUT_DIR, filename))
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
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",   # ship COLOR_0; the zone colours live there, not in the
        export_all_vertex_colors=False,  # material, so this is not optional
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
    )
    print(f"[{tag}] EXPORTED {out} ({os.path.getsize(out)} bytes, {tri_count(obj)} triangles)")
    return out
