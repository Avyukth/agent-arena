# normalcheck.py — is this shell closed, and do its normals face OUT?
#
# The skin is the one organ where this matters twice over: the page drives its opacity from a
# per-harness armor value, so an inverted normal shows as a black hole at armor 1.0 and as a
# ghost silhouette at armor 0.0. Neither failure is visible in a solid Workbench preview, which
# happily shades backfaces, and neither shows up in the build log.
#
# Reports: signed volume (positive = outward winding), non-manifold edge count, and the share of
# faces whose normal points away from the mesh centroid.
#
# Blender --background --python tools/blender/normalcheck.py -- <glb>
import bpy
import bmesh
import sys
import os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0] if argv else "assets/organs/skin.glb"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=os.path.abspath(GLB))

for o in [x for x in bpy.context.scene.objects if x.type == "MESH"]:
    me = o.data
    volume = 0.0
    for poly in me.polygons:
        vs = [me.vertices[i].co for i in poly.vertices]
        for i in range(1, len(vs) - 1):
            volume += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0

    centre = Vector((0.0, 0.0, 0.0))
    for v in me.vertices:
        centre += v.co
    centre /= max(1, len(me.vertices))
    outward = 0
    for poly in me.polygons:
        if (poly.center - centre).dot(poly.normal) > 0:
            outward += 1
    share = 100.0 * outward / max(1, len(me.polygons))

    bm = bmesh.new()
    bm.from_mesh(me)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    weird_edges = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bm.free()

    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print(f"[nc] {o.name}: {tris} tris, {len(me.polygons)} faces")
    print(f"[nc]   signed volume {volume * 1000:.2f} litres "
          f"({'OUTWARD' if volume > 0 else '*** INWARD — normals inverted ***'})")
    print(f"[nc]   {share:.1f}% of faces point away from the centroid")
    print(f"[nc]   boundary edges (holes): {open_edges}   non-manifold edges: {weird_edges}")
    verdict = (volume > 0 and open_edges == 0 and weird_edges == 0)
    print(f"[nc]   -> {'closed shell, outward-facing' if verdict else 'NOT a clean closed shell'}")
