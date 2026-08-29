# liver.py — largest abdominal organ: wedge with big right / small left lobe,
# falciform crease, concave visceral face, green gallbladder under the edge.
#
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/liver.py
#
# ANATOMY (ANATOMY-REFERENCE.md, body cm: origin sternal notch,
# +x anatomical LEFT, +y superior, +z anterior):
#   22 x 16 x 11 cm, 1.5 kg, center (−6, −17, +1)
#   spans x −16 → +6, y −12 → −25, z −8 → +8
#   right lobe ~2/3, left lobe a flatter tongue; falciform crease at x ≈ −1
#   gallbladder 8 x 3 cm at (−7, −24, +5), tip-forward ~30°
#
# DETERMINISM: no randomness. Same script, same mesh.
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "organs")
TRI_BUDGET = 5000
CM = 0.01

# Anatomy Atelier palette: muted, desaturated, several materials in one organ.
LIVER_HEX = "#C08A80"          # dusty rose-brown parenchyma
LIVER_VISCERAL = "#A87068"     # slightly deeper underside
FALCIFORM_HEX = "#EDE4D4"      # cream ligament
GALL_HEX = "#8A9A58"           # muted olive
PORTAL_HEX = "#C9B17A"         # gold portal tree
HEPATIC_HEX = "#7E7AA8"        # lavender hepatic veins
ARTERY_HEX = "#C48880"         # dusty rose artery
VESSEL_HEX = "#6B4A58"         # deep maroon-purple twigs


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def count_tris(obj):
    return sum((len(p.vertices) - 2) for p in obj.data.polygons)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.metaballs, bpy.data.objects, bpy.data.materials):
        for item in list(block):
            block.remove(item)


def mesh_from_bm(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def set_vertex_color(obj, hex_color):
    me = obj.data
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="POINT")
    r, g, b = hex_rgb(hex_color)
    col = (r, g, b, 1.0)
    for i in range(len(me.vertices)):
        attr.data[i].color = col
    me.color_attributes.active_color = attr


def color_liver_body(obj):
    """Parenchyma + cream falciform band + darker visceral face."""
    me = obj.data
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="POINT")
    base = hex_rgb(LIVER_HEX)
    visc = hex_rgb(LIVER_VISCERAL)
    cream = hex_rgb(FALCIFORM_HEX)
    for i, v in enumerate(me.vertices):
        p = v.co
        fx = p.x + 1.0
        fw = math.exp(-(fx * fx) / 1.15) * max(0.0, (p.z + 1.0) / 8.0) * max(0.0, (p.y + 23.0) / 12.0)
        vw = max(0.0, min(1.0, (-p.y - 18.0) / 8.0)) * max(0.0, 1.0 - max(0.0, p.z) / 6.0)
        r = base[0] * (1 - vw) + visc[0] * vw
        g = base[1] * (1 - vw) + visc[1] * vw
        b = base[2] * (1 - vw) + visc[2] * vw
        r = r * (1 - fw) + cream[0] * fw
        g = g * (1 - fw) + cream[1] * fw
        b = b * (1 - fw) + cream[2] * fw
        attr.data[i].color = (r, g, b, 1.0)
    me.color_attributes.active_color = attr


def smoothstep(x, a, b):
    if b == a:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def map_liver(p):
    """Unit-sphere → body cm. One wedge, not two welded hemispheres.

    A hemisphere-split + equator collapse cinched the mesh into a candy-wrapper
    fan. This version tapers the left tongue, cuts a *surface* falciform groove
    on the front-top only, and keeps vertex spacing intact.
    """
    # p.x = −1 anatomical right pole, +1 left pole.
    x = -5.0 + p.x * 11.05          # −16.05 → +6.05
    z = 0.6 + p.z * 6.1
    if p.y >= 0.0:
        y = -17.2 + p.y * 5.15      # top ≈ −12.05
    else:
        y = -17.2 + p.y * 8.15      # bottom ≈ −25.35

    # Left lobe is a thinner, shorter tongue; right lobe keeps the bulk.
    taper = 1.0 - 0.66 * smoothstep(x, -2.8, 6.2)
    y = -17.6 + (y + 17.6) * (0.38 + 0.62 * taper)
    z = 0.6 + (z - 0.6) * (0.42 + 0.58 * taper)

    # Right-lobe diaphragmatic dome.
    if x < -1.5 and p.y > 0.0:
        y += 1.1 * p.y * smoothstep(-x, 1.5, 12.0)

    # Falciform: a groove on the anterior-superior face, plus a superior
    # silhouette notch. Do not cinch the whole waist (that made the fan).
    fx = x + 1.0
    fw = math.exp(-(fx * fx) / 1.20)
    front = max(0.0, p.z + 0.05)
    top = max(0.0, p.y + 0.12)
    y -= 2.35 * fw * top * (0.30 + 0.70 * front)
    z -= 1.85 * fw * front

    # Visceral dish (stomach / right-kidney bed).
    if p.y < 0.0:
        y += 2.1 * math.exp(-((x + 3.0) ** 2) / 38.0 - ((z - 1.0) ** 2) / 22.0) * (-p.y)

    # Costal-margin slope: right inferior hangs lower than the left tip.
    if p.y < 0.0:
        y -= 2.0 * smoothstep(-x, -1.0, 12.0) * (-p.y)

    # Sharp-ish anterior-inferior edge.
    if p.y < 0.0 and p.z > 0.35:
        z *= 0.70 + 0.30 * (1.0 + p.y)

    # Soft diaphragm — a hard clamp flattened the top into a table.
    y_d = -12.05 - 0.012 * ((x + 6.0) ** 2 + 0.4 * z * z)
    if y > y_d:
        y = y_d + (y - y_d) * 0.14

    # Gallbladder fossa, visceral-anterior.
    d2g = (x + 7.2) ** 2 + (y + 23.0) ** 2 + (z - 5.0) ** 2
    y += 1.05 * math.exp(-d2g / 7.5)

    # Porta hepatis.
    d2p = (x + 4.0) ** 2 + (y + 20.2) ** 2 + (z + 2.0) ** 2
    pull = math.exp(-d2p / 9.0)
    z += 0.65 * pull
    y += 0.30 * pull

    return Vector((x, y, z))


def build_liver_body():
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    for v in bm.verts:
        v.co = map_liver(v.co)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_from_bm(bm, "Liver")
    print(f"[liver] body tris={count_tris(obj)}")
    return obj


def gb_neck_on_liver(liver):
    """Sit the neck in the visceral fossa, not on the sharp inferior rim.

    The fundus should *peek* below the edge, not hang off it as a drop.
    """
    # Fossa: underside, slightly behind the anterior edge, x ≈ −7.
    return Vector((-7.0, -21.2, 3.4))


def build_gallbladder(neck):
    """Pear 8 x 3 cm. Fat neck so it reads as attached, fundus peeking below."""
    profile = [
        (0.62, 0.20),
        (0.85, -0.40),
        (1.25, -1.50),
        (1.55, -2.80),
        (1.62, -4.10),
        (1.48, -5.30),
        (1.10, -6.20),
        (0.55, -6.85),
        (0.18, -7.20),
        (0.00, -7.40),
    ]
    segs = 14
    bm = bmesh.new()
    rings = []
    for r, y in profile:
        ring = []
        for j in range(segs):
            a = (j / segs) * math.pi * 2.0
            ring.append(bm.verts.new((r * math.cos(a), y, r * math.sin(a))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(segs):
            j1 = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_from_bm(bm, "Gallbladder")

    obj.location = neck
    obj.rotation_euler = (math.radians(-38.0), math.radians(5.0), math.radians(3.0))
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    print(f"[liver] gallbladder tris={count_tris(obj)} neck=({neck.x:.1f},{neck.y:.1f},{neck.z:.1f})")
    return obj


def loft_poly(pts, stations, sides, radius, name):
    """Raised tube. radius may be a float or (t)->float."""
    samples = []
    pts = [Vector(p) for p in pts]
    for i in range(len(pts) - 1):
        n = 6
        for k in range(n):
            samples.append(pts[i].lerp(pts[i + 1], k / n))
    samples.append(pts[-1])
    acc = [0.0]
    for i in range(1, len(samples)):
        acc.append(acc[-1] + (samples[i] - samples[i - 1]).length)
    total = acc[-1] or 1.0
    rings = []
    j = 0
    for i in range(stations + 1):
        s = total * i / stations
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        span = acc[j + 1] - acc[j]
        u = 0.0 if span < 1e-9 else (s - acc[j]) / span
        rings.append(samples[j].lerp(samples[j + 1], u))
    tangents = []
    for i, P in enumerate(rings):
        if i == 0:
            t = rings[1] - rings[0]
        elif i == len(rings) - 1:
            t = rings[i] - rings[i - 1]
        else:
            t = rings[i + 1] - rings[i - 1]
        tangents.append(t.normalized() if t.length > 1e-9 else Vector((0, 1, 0)))
    t0 = tangents[0]
    min_i = min(range(3), key=lambda i: abs(t0[i]))
    ref = Vector((0, 0, 0)); ref[min_i] = 1.0
    n0 = t0.cross(ref)
    if n0.length < 1e-8:
        n0 = t0.cross(Vector((1, 0, 0)))
    n0.normalize()
    normals = [n0]
    binormals = [t0.cross(n0).normalized()]
    for i in range(1, len(rings)):
        prev, t = tangents[i - 1], tangents[i]
        axis = prev.cross(t)
        if axis.length > 1e-8:
            rot = Matrix.Rotation(prev.angle(t), 3, axis.normalized())
            ni = (rot @ normals[i - 1]).normalized()
        else:
            ni = normals[i - 1].copy()
        ni = (ni - t * ni.dot(t)).normalized()
        normals.append(ni)
        binormals.append(t.cross(ni).normalized())
    bm = bmesh.new()
    verts = []
    for i, P in enumerate(rings):
        t = i / max(1, stations)
        r = radius(t) if callable(radius) else radius
        ring = []
        for j in range(sides):
            a = (j / sides) * math.pi * 2.0
            ring.append(bm.verts.new(P + normals[i] * math.cos(a) * r + binormals[i] * math.sin(a) * r))
        verts.append(ring)
    for i in range(stations):
        for j in range(sides):
            j1 = (j + 1) % sides
            bm.faces.new((verts[i][j], verts[i][j1], verts[i + 1][j1], verts[i + 1][j]))
    c0 = bm.verts.new(rings[0]); c1 = bm.verts.new(rings[-1])
    for j in range(sides):
        j1 = (j + 1) % sides
        bm.faces.new((c0, verts[0][j1], verts[0][j]))
        bm.faces.new((c1, verts[-1][j], verts[-1][j1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, name)


def fan(origin, tips, radius, name, hex_color, stations=7, sides=5):
    """Raised branching tree — the Atelier cue that this is an organ, not a rock."""
    objs = []
    o = Vector(origin)
    for i, tip in enumerate(tips):
        tip = Vector(tip)
        mid = o.lerp(tip, 0.48)
        # Keep the whole branch proud of the anterior face.
        mid = Vector((mid.x, mid.y, max(mid.z, 5.2)))
        obj = loft_poly([o, mid, tip], stations, sides, radius, f"{name}{i}")
        set_vertex_color(obj, hex_color)
        objs.append(obj)
    return objs


def build_vessels():
    """Portal (gold), hepatic veins (lavender), falciform ligament (cream),
    plus short porta trunks. Surface trees are the recognition cue."""
    objs = []
    # Cream falciform as a raised strip down the anterior split.
    lig = loft_poly(
        [(-1.0, -12.4, 1.2), (-1.0, -14.8, 3.6), (-1.0, -17.5, 5.2),
         (-1.2, -20.2, 5.4), (-1.4, -22.6, 4.6)],
        10, 5, 0.13, "FalciformLig",
    )
    set_vertex_color(lig, FALCIFORM_HEX)
    objs.append(lig)

    # Trees sit ON the anterior/diaphragmatic face (z ≈ +5), not inside the
    # parenchyma — buried tubes vanished in the first colour pass.
    porta_ant = (-3.6, -16.2, 5.9)
    objs += fan(porta_ant, [
        (-10.5, -15.0, 5.4),
        (-12.2, -18.2, 4.8),
        (-9.0, -21.0, 5.3),
        (-6.5, -20.4, 5.8),
        (1.8, -17.4, 4.6),
        (-1.2, -19.6, 5.4),
    ], 0.14, "Portal", PORTAL_HEX)

    objs += fan(porta_ant, [
        (-13.0, -16.8, 4.2),
        (-7.4, -22.4, 5.6),
        (3.4, -16.6, 3.8),
    ], 0.09, "PortalTwig", VESSEL_HEX, stations=6, sides=5)

    hep_ant = (-4.0, -14.0, 5.4)
    objs += fan(hep_ant, [
        (-10.0, -13.6, 5.0),
        (-6.2, -12.8, 5.6),
        (-1.5, -13.4, 5.8),
        (1.4, -15.2, 4.8),
        (-8.0, -16.2, 5.2),
    ], 0.15, "Hepatic", HEPATIC_HEX)

    ivc = loft_poly([(-2.4, -12.6, -2.4), (-2.4, -18.0, -3.2), (-2.4, -23.0, -3.6)],
                    8, 6, 0.45, "IVC")
    set_vertex_color(ivc, HEPATIC_HEX)
    objs.append(ivc)
    aorta = loft_poly([(-0.6, -13.0, -4.0), (-0.6, -18.0, -4.4), (-0.6, -23.0, -4.6)],
                      8, 6, 0.38, "Aorta")
    set_vertex_color(aorta, ARTERY_HEX)
    objs.append(aorta)
    return objs


def print_bbox(obj, tag):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    print(
        f"[{tag}] bbox cm  x=[{lo.x:.1f},{hi.x:.1f}] ({hi.x - lo.x:.1f})  "
        f"y=[{lo.y:.1f},{hi.y:.1f}] ({hi.y - lo.y:.1f})  "
        f"z=[{lo.z:.1f},{hi.z:.1f}] ({hi.z - lo.z:.1f})"
    )
    return lo, hi


def join_and_budget(parts):
    # Decimate the parenchyma alone so vessels and the gallbladder keep their shape.
    liver = parts[0]
    extras = parts[1:]
    extra_tris = sum(count_tris(o) for o in extras)
    room = max(1200, TRI_BUDGET - extra_tris)
    body_tris = count_tris(liver)
    if body_tris > room:
        bpy.ops.object.select_all(action="DESELECT")
        liver.select_set(True)
        bpy.context.view_layer.objects.active = liver
        dec = liver.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = room / body_tris
        bpy.ops.object.modifier_apply(modifier=dec.name)
        print(f"[liver] body decimate {body_tris} → {count_tris(liver)} (extras={extra_tris})")
        color_liver_body(liver)  # re-bake after collapse

    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = liver
    bpy.ops.object.join()
    print(f"[liver] joined tris={count_tris(liver)}")
    for poly in liver.data.polygons:
        poly.use_smooth = True
    return liver


def place_and_export(obj):
    obj.scale = (CM, CM, CM)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(os.path.join(OUT_DIR, "liver.glb"))
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=False,
        export_materials="NONE",
        export_vertex_color="ACTIVE",
        export_active_vertex_color_when_no_material=True,
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=12,
        export_draco_normal_quantization=8,
        export_draco_color_quantization=10,
    )
    print(f"[liver] EXPORTED {out} ({os.path.getsize(out)} bytes, {count_tris(obj)} tris)")
    return out


def main():
    clear_scene()
    liver = build_liver_body()
    print_bbox(liver, "liver-body")
    color_liver_body(liver)
    gall = build_gallbladder(gb_neck_on_liver(liver))
    set_vertex_color(gall, GALL_HEX)
    print_bbox(gall, "gallbladder")
    vessels = build_vessels()
    liver = join_and_budget([liver, gall] + vessels)
    print_bbox(liver, "liver-joined")
    place_and_export(liver)


if __name__ == "__main__":
    main()
