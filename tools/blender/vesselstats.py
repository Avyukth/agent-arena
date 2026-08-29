# vesselstats.py — measure how THICK each vessel actually is in the source model.
#
# The question this settles: when a vessel renders as a hair, is that decimation damage or is the
# vessel genuinely that thin? Raising the budget only helps in the first case, and the two look
# identical in a render.
#
# METHOD. The obvious estimator, radius = 2 * volume / area (exact for a cylinder), is WRONG on
# this model: every one of the 104 vessels is an open surface -- HRA cuts them off with open
# lumens at the model boundary -- so the enclosed volume is meaningless. It put the descending
# aorta at 0.26 mm and the left subclavian at 63 mm.
#
# What works on an open surface is the shape diameter function: from each sampled vertex, fire a
# ray back along its inward normal and take the distance to the far wall. That is the local
# tube diameter by construction, and it does not care whether the ends are capped. Reported at
# FULL source resolution, so the number describes the anatomy and not the build.
#
# Blender --background --python tools/blender/vesselstats.py -- <in.glb> [radius_mm_cut] [samples]
import bpy
import sys
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = argv[0]
CUT = float(argv[1]) if len(argv) > 1 else 2.0        # mm radius
SAMPLES = int(argv[2]) if len(argv) > 2 else 220

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(SRC))


def radius_mm(o):
    """Median shape-diameter over sampled vertices, halved. Deterministic: a fixed stride, not
    a random sample."""
    me = o.data
    verts = [v.co.copy() for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    if not polys:
        return 0.0
    bvh = BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)
    n = len(me.vertices)
    stride = max(1, n // SAMPLES)
    hits = []
    for i in range(0, n, stride):
        v = me.vertices[i]
        nrm = v.normal
        if nrm.length < 1e-9:
            continue
        # MARCH the ray; do not stop at the first hit. Some of these vessels are modelled with
        # a real wall thickness, so the first hit is the inner wall a fraction of a millimetre
        # away — that put the vena cava at 0.31 mm when it is nearer 10. The far wall is the
        # LAST hit along the ray, and outer-to-outer is the calibre we want either way.
        origin = v.co - nrm * 1e-5
        direction = -nrm
        travelled = 0.0
        for _ in range(8):
            hit = bvh.ray_cast(origin, direction, 1.0)
            if hit[0] is None:
                break
            travelled += hit[3] + 1e-5
            origin = hit[0] - nrm * 1e-5
        if travelled > 1e-6:
            hits.append(travelled)
    if not hits:
        return 0.0
    hits.sort()
    return hits[len(hits) // 2] * 1000.0 / 2.0        # metres -> mm, diameter -> radius


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def apparent_width_mm(o, view=(0.0, -1.0, 0.0)):
    """Mean on-screen width of this vessel from the front, in mm.

    Thickness alone is the wrong criterion: the brachiocephalic vein measures 0.3 mm thick
    because a cadaver's veins are collapsed flat, yet it is one of the most VISIBLE things in
    the render because it is flat and WIDE. What decides visibility is projected area.

    For a surface, the silhouette area is 0.5 * sum(|n . v| * face_area). Divide by the
    vessel's length along its own long axis and you get the mean width it presents to camera.
    """
    me = o.data
    v = Vector(view).normalized()
    projected = 0.0
    for p in me.polygons:
        projected += abs(p.normal.dot(v)) * p.area
    projected *= 0.5
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for vert in me.vertices:
        lo = Vector((min(lo.x, vert.co.x), min(lo.y, vert.co.y), min(lo.z, vert.co.z)))
        hi = Vector((max(hi.x, vert.co.x), max(hi.y, vert.co.y), max(hi.z, vert.co.z)))
    extent = hi - lo
    length = max(extent.x, extent.z) or 1e-6      # the two axes the front view shows
    return projected / length * 1000.0, projected * 1e6   # mm, mm^2


rows = []
for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    width, proj = apparent_width_mm(o)
    rows.append((radius_mm(o), tris(o), o.name, width, proj))
rows.sort()

total = sum(r[1] for r in rows)
PAGE_PX = 900.0                       # a generous full-height render of the 1.83 m body
MM_PER_PX = 1830.0 / PAGE_PX          # ~2.03 mm of anatomy per pixel

print(f"[vs] {len(rows)} parts, {total} tris total, {SAMPLES} ray samples per part")
print(f"[vs] page scale: {PAGE_PX:.0f} px for 1.83 m -> 1 px = {MM_PER_PX:.2f} mm")

by_width = sorted(rows, key=lambda x: x[3])
print("\n[vs] --- triangle spend by APPARENT WIDTH from the front ---")
bands = [(0.0, 1.0), (1.0, 2.0), (2.0, 4.0), (4.0, 8.0), (8.0, 9999.0)]
for lo, hi in bands:
    sel = [x for x in by_width if lo <= x[3] < hi]
    if not sel:
        continue
    t = sum(x[1] for x in sel)
    px = (lo + min(hi, 20.0)) / 2.0 / MM_PER_PX
    print(f"[vs] {lo:5.1f}-{hi:6.1f} mm wide (~{px:4.1f} px): {len(sel):3d} parts, "
          f"{t:7d} tris ({100.0 * t / total:5.1f}%)")

sub = [x for x in by_width if x[3] < MM_PER_PX]
print(f"\n[vs] SUB-PIXEL at page scale (< {MM_PER_PX:.2f} mm wide): {len(sub)} parts, "
      f"{sum(x[1] for x in sub)} tris ({100.0 * sum(x[1] for x in sub) / total:.1f}%)")
for r, t, name, w, proj in sorted(sub, key=lambda x: -x[1])[:20]:
    print(f"[vs]   {w:5.2f} mm wide  r={r:5.2f}  {t:6d} tris  {name}")

vis = [x for x in by_width if x[3] >= MM_PER_PX]
print(f"\n[vs] VISIBLE (>= {MM_PER_PX:.2f} mm wide): {len(vis)} parts, "
      f"{sum(x[1] for x in vis)} tris")
for r, t, name, w, proj in sorted(vis, key=lambda x: -x[3])[:20]:
    print(f"[vs]   {w:5.2f} mm wide  r={r:5.2f}  {t:6d} tris  {name}")
