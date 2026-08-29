# bp3d_register.py — put BodyParts3D organs into the HRA body frame.
#
# THE CONSTRAINT
# --------------
# Every organ on the page has to live inside ONE body. The HRA (HuBMAP Human Reference Atlas)
# glTF models already satisfy that: they are all registered to a single 1.83 m male frame,
# metres, origin at mid-body, Z-up once Blender has imported them. BodyParts3D (DBCLS) is the
# only free source for the organs HRA has no model of — gallbladder, stomach, adrenal glands —
# but it ships its own frame. A BP3D mesh dropped in raw lands a kilometre off-body, because
# BP3D is in millimetres about a different origin. This file is the one place that knows how to
# reconcile the two, so no caller ever has to nudge an organ by hand.
#
# WHAT THE TRANSFORM ACTUALLY IS
# ------------------------------
# Derived, not assumed — see `fit` below and anatomy/BP3D-REGISTRATION.md. The answer is
# simpler than expected:
#
#     hra_metres = 0.001 * bp3d_millimetres + BP3D_ORIGIN_IN_HRA
#
# There is NO rotation. BodyParts3D .obj files are natively stored +X = subject's left,
# +Y = posterior, +Z = superior — the same handed convention HRA uses. The 90-degree axis swap
# that everyone expects here is an artefact of Blender's OBJ importer, which by default assumes
# Wavefront files are Y-up and rotates them on the way in. We therefore import with the axis
# conversion switched OFF (forward_axis="Y", up_axis="Z") and the rotation term disappears.
# Import a BP3D .obj with Blender's defaults instead and you must additionally undo that
# importer rotation — BLENDER_DEFAULT_IMPORT_FIX below is exactly that undo, kept so the
# numbers reported by tools/blender/frames.py (which uses the default import) still reconcile.
#
# HOW MUCH TO TRUST IT
# --------------------
# The two atlases are two different cadavers. The fit residual across ten paired organs is
# ~3.5 cm RMS and that floor is anatomical, not numerical: it will not go down, and tuning it
# down would be fitting one man's viscera to another's. Good enough to place a gap-filler organ
# in the right fossa; NOT good enough for anything that needs surface contact to be exact.
#
# DETERMINISM
# -----------
# No clocks, no RNG, no dict-order dependence: every file list is sorted before use and every
# constant below is a literal. Re-running `fit` on the same inputs reproduces these constants
# bit for bit.
#
# USAGE
#   Blender --background --python tools/blender/bp3d_register.py -- place <obj>...
#       import the given BP3D .obj files into the HRA frame and print where they landed
#   Blender --background --python tools/blender/bp3d_register.py -- scene <out.glb> \
#           --bp3d <obj>... --hra <glb>...
#       build a mixed scene (BP3D organs registered, HRA organs as-is) and export it, so
#       tools/blender/preview.py can render the pair and a human can LOOK at the result
#   Blender --background --python tools/blender/bp3d_register.py -- fit
#       re-derive the transform from the paired-organ fiducials and print per-organ residuals
#   Blender --background --python tools/blender/bp3d_register.py -- check
#       measure the four gap-filler organs against their HRA neighbours (gallbladder/liver,
#       adrenals/kidneys, stomach/liver+lungs) and print the gaps in centimetres

import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

# --------------------------------------------------------------------------------------------
# The transform.
# --------------------------------------------------------------------------------------------

# BodyParts3D is millimetres; HRA is metres. Fitting scale as a free parameter over the
# fiducials gives 0.994e-3 (surface-centroid) and 1.13e-3 (bbox-centre) — i.e. the fiducials do
# NOT pin the scale better than about +/-10%, because the centroid scatter between two different
# bodies is the same size as the signal. Independent evidence (per-organ bounding-box diagonal
# ratios, median 1.03) agrees with unity. So we take the physically meaningful value: both
# atlases claim to be an adult male reference body, and the only real unit difference is mm->m.
BP3D_TO_HRA_SCALE = 0.001

# Where the BodyParts3D origin sits in the HRA frame, in metres. Least-squares over the ten
# paired organs with scale and rotation fixed as above. Leave-one-out moves this by at most
# 0.7 cm; swapping the centroid estimator moves it by 0.4 cm. The x term is not zero because the
# HRA body's own midline is not: its left and right kidney centroids straddle x = +0.0045.
BP3D_ORIGIN_IN_HRA = (0.0043, 0.0965, -0.7261)

# Undo for Blender's default OBJ import rotation (forward=-Z, up=Y), which maps a raw file
# coordinate (x, y, z) to world (x, -z, y). Only needed if you imported with the defaults.
BLENDER_DEFAULT_IMPORT_FIX = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def bp3d_to_hra() -> Matrix:
    """4x4 taking raw BodyParts3D file coordinates (mm) to HRA world coordinates (m)."""
    return Matrix.Translation(Vector(BP3D_ORIGIN_IN_HRA)) @ Matrix.Scale(BP3D_TO_HRA_SCALE, 4)


def import_bp3d(paths, name=None):
    """Import BodyParts3D .obj files already placed in the HRA frame; return one joined object.

    Axis conversion is disabled on purpose (see the header): BP3D files are already Z-up in the
    HRA handedness, and letting Blender "helpfully" rotate them is what makes this problem look
    like it needs a 90-degree fix.
    """
    before = set(bpy.context.scene.objects)
    for p in sorted(paths):
        bpy.ops.wm.obj_import(
            filepath=os.path.abspath(p),
            forward_axis="Y",
            up_axis="Z",
            global_scale=1.0,
        )
    fresh = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    if not fresh:
        return None
    M = bp3d_to_hra()
    # ROOTS ONLY. Setting matrix_world on a child writes its LOCAL matrix so that the composed
    # world matrix comes out right — so if the parent is transformed too, the child inherits the
    # parent's move and then gets its own, and the transform is applied twice. z_register.py hit
    # exactly this and the symptom was an organ displaced by one full offset with x and y
    # perfect, which reads as a bad constant rather than as a traversal bug.
    #
    # This has never bitten HERE because BodyParts3D ships .obj, whose importer creates no
    # parenting, so every object is already a root. That makes it a trap rather than a bug: the
    # first .glb routed through this function would silently double. Filtering costs nothing and
    # is a no-op for the .obj path (o.parent is None, so None not in fresh -> root).
    roots = [o for o in fresh if o.parent not in fresh]
    for o in roots:
        o.matrix_world = M @ o.matrix_world
    bpy.ops.object.select_all(action="DESELECT")
    for o in fresh:
        o.select_set(True)
    bpy.context.view_layer.objects.active = fresh[0]
    if len(fresh) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    if name:
        obj.name = name
    return obj


# --------------------------------------------------------------------------------------------
# Provenance: which BodyParts3D element files make up which organ, and which HRA model it pairs
# with. Element files are keyed by FMA concept id and resolved through the two mapping tables
# DBCLS ships, so the membership is theirs, not ours.
# --------------------------------------------------------------------------------------------

# The reference geometry is bulk third-party data and deliberately lives outside this repo.
# ANATOMY_DIR overrides the default sibling-checkout location.
ANATOMY = os.environ.get(
    "ANATOMY_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                 "harness-exploration", "anatomy"))
BP3D_DIR = os.path.normpath(os.path.join(ANATOMY, "refmodels", "bp3d"))
HRA_DIR = os.path.normpath(os.path.join(ANATOMY, "refmodels"))
MAPPINGS = [os.path.normpath(os.path.join(ANATOMY, "downloads", n))
            for n in ("partof_element_parts.txt", "isa_element_parts.txt")]

# organ -> (FMA concept ids, paired HRA model or None for the gap-fillers)
FIDUCIALS = {
    "liver": (["FMA13365", "FMA15748", "FMA15749", "FMA15750", "FMA15751"], "VH_M_Liver.glb"),
    "kidney_l": (["FMA7205"], "VH_M_Kidney_L.glb"),
    "kidney_r": (["FMA7204"], "VH_M_Kidney_R.glb"),
    "bladder": (["FMA15900"], "VH_M_Urinary_Bladder.glb"),
    "pancreas": (["FMA7198"], "VH_M_Pancreas.glb"),
    "spleen": (["FMA7196"], "VH_M_Spleen.glb"),
    "heart": (["FMA7088"], "VH_M_Heart.glb"),
    "lungs": (["FMA7309", "FMA7310"], "VH_M_Lung.glb"),
    "small_intest": (["FMA7200"], "VH_M_Small_Intestine.glb"),
    "large_intest": (["FMA7201"], "SBU_M_Intestine_Large.glb"),
}
TARGETS = {
    "gallbladder": (["FMA7202"], None),
    "stomach": (["FMA7148"], None),
    "adrenal_l": (["FMA15630"], None),
    "adrenal_r": (["FMA15629"], None),
}


def element_files(concept_ids):
    """Resolve FMA concept ids to on-disk BodyParts3D .obj paths, sorted and deduplicated."""
    want = set(concept_ids)
    ids = set()
    for m in MAPPINGS:
        if not os.path.exists(m):
            continue
        with open(m, encoding="utf-8", errors="replace") as f:
            next(f, None)
            for line in f:
                p = line.rstrip("\n").split("\t")
                if len(p) >= 3 and p[0] in want:
                    ids.add(p[2])
    return [os.path.join(BP3D_DIR, i + ".obj") for i in sorted(ids)
            if os.path.exists(os.path.join(BP3D_DIR, i + ".obj"))]


# --------------------------------------------------------------------------------------------
# Measurement helpers.
# --------------------------------------------------------------------------------------------

def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def import_hra(name):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HRA_DIR, name))
    return [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]


def triangles(objects):
    """World-space triangle array (N, 3, 3) for the given mesh objects."""
    import numpy as np
    out = []
    for o in objects:
        me = o.data
        me.calc_loop_triangles()
        M = np.array(o.matrix_world.to_4x4())
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        idx = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get("vertices", idx)
        out.append(co[idx.reshape(-1, 3)])
    return np.concatenate(out, axis=0) if out else None


def surface_centroid(T):
    """Area-weighted centroid. Chosen over the vertex mean because the two atlases tessellate
    very differently, and over the bounding-box centre because a single thin protrusion (a
    hepatic vein stub, a bronchus) drags a bbox around by centimetres."""
    import numpy as np
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2.0
    return (((a + b + c) / 3.0) * area[:, None]).sum(axis=0) / area.sum()


def bbox(T):
    return T.reshape(-1, 3).min(axis=0), T.reshape(-1, 3).max(axis=0)


# --------------------------------------------------------------------------------------------
# Commands.
# --------------------------------------------------------------------------------------------

def cmd_place(args):
    clear()
    # Several element files can make up one organ, so they are joined; name the result after the
    # whole set rather than after whichever member happened to end up active.
    label = os.path.splitext(os.path.basename(sorted(args)[0]))[0] if args else "bp3d"
    if len(args) > 1:
        label += f"+{len(args) - 1}"
    obj = import_bp3d(args, name=label)
    if obj is None:
        print("[bp3d] nothing imported")
        return
    T = triangles([obj])
    lo, hi = bbox(T)
    c = surface_centroid(T)
    print(f"[bp3d] {obj.name}: centroid=({c[0]:+.4f},{c[1]:+.4f},{c[2]:+.4f}) m  "
          f"bbox=({lo[0]:+.4f},{lo[1]:+.4f},{lo[2]:+.4f})..({hi[0]:+.4f},{hi[1]:+.4f},{hi[2]:+.4f})")


BP3D_TINT = (0.85, 0.16, 0.13, 1.0)   # the registered gap-filler organ
HRA_TINT = (0.35, 0.55, 0.80, 1.0)    # the HRA neighbour it has to sit against


def _tint(objects, rgba):
    """Bake a flat colour into a vertex colour layer and a material.

    The whole point of the render is to see whether the BP3D organ landed against the right HRA
    surface; a monochrome render of two overlapping organs cannot answer that, so the two
    atlases have to be different colours before preview.py ever sees the file.
    """
    for o in objects:
        me = o.data
        for a in list(me.color_attributes):
            me.color_attributes.remove(a)
        attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
        attr.data.foreach_set("color", list(rgba) * len(attr.data))
        me.color_attributes.active_color = attr
        me.materials.clear()
        mat = bpy.data.materials.new(o.name + "_mat")
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
        me.materials.append(mat)


def cmd_scene(args):
    out = args[0]
    mode, bp, hra = None, [], []
    for a in args[1:]:
        if a == "--bp3d":
            mode = bp
        elif a == "--hra":
            mode = hra
        elif mode is not None:
            mode.append(a)
    clear()
    if bp:
        obj = import_bp3d(bp, name="bp3d")
        _tint([obj], BP3D_TINT)
    for h in sorted(hra):
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(h))
        _tint([o for o in bpy.context.scene.objects
               if o not in before and o.type == "MESH"], HRA_TINT)
    # export_vertex_color defaults to MATERIAL, which drops a colour attribute no shader node
    # reads — and then preview.py's "vertex" mode renders the whole scene white and the render
    # proves nothing. ACTIVE forces the layer out.
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(out), export_format="GLB",
                              export_vertex_color="ACTIVE")
    print(f"[bp3d] wrote {out}  (red = BodyParts3D, blue = HRA)")


def cmd_fit(_args):
    """Re-derive the transform from the paired organs and print residuals.

    Only the translation is solved. Scale and rotation are held at their physical values for the
    reason given in the header: with ten noisy fiducials from two different bodies, letting them
    float produces a 9-degree tilt about the body's long axis and a 12% scale spread that the
    data cannot support — the fiducial cloud is 12.5 cm tall but only 4 cm wide, so a spin about
    the vertical costs the solver almost nothing and buys 0.2 cm of RMS on a 3.5 cm noise floor.
    """
    import numpy as np
    rows = []
    for organ in sorted(FIDUCIALS):
        cids, glb = FIDUCIALS[organ]
        files = element_files(cids)
        if not files or not os.path.exists(os.path.join(HRA_DIR, glb)):
            print(f"[fit] skip {organ}: missing geometry")
            continue
        clear()
        obj = import_bp3d(files)
        a = surface_centroid(triangles([obj]))
        clear()
        b = surface_centroid(triangles(import_hra(glb)))
        rows.append((organ, len(files), a, b))
        print(f"[fit] {organ:14s} files={len(files):4d} bp3d->hra=({a[0]:+.4f},{a[1]:+.4f},{a[2]:+.4f}) "
              f"hra=({b[0]:+.4f},{b[1]:+.4f},{b[2]:+.4f})")
    if len(rows) < 4:
        print("[fit] not enough fiducials")
        return
    # The BP3D centroids are already in HRA metres, so what is left to solve is a pure offset.
    A = np.array([r[2] for r in rows])
    B = np.array([r[3] for r in rows])
    delta = (B - A).mean(axis=0)
    t = np.array(BP3D_ORIGIN_IN_HRA) + delta
    print(f"\n[fit] solved BP3D_ORIGIN_IN_HRA = ({t[0]:+.4f}, {t[1]:+.4f}, {t[2]:+.4f})  "
          f"(shift from the committed constant: {np.linalg.norm(delta) * 100:.2f} cm)")
    res = np.linalg.norm((A + delta) - B, axis=1) * 100.0
    for (organ, _, _, _), r in zip(rows, res):
        print(f"[fit]   {organ:14s} residual = {r:5.2f} cm")
    print(f"[fit] RMS={np.sqrt((res ** 2).mean()):.2f} cm  "
          f"median={np.median(res):.2f} cm  max={res.max():.2f} cm")


def _bvh(objects):
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for o in objects:
        me = o.data
        me.calc_loop_triangles()
        base = len(verts)
        verts.extend([o.matrix_world @ v.co for v in me.vertices])
        faces.extend([[base + i for i in t.vertices] for t in me.loop_triangles])
    return BVHTree.FromPolygons(verts, faces)


_RAY_DIRS = [Vector(d) for d in
             ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]


def _inside(tree, p, far=3.0):
    """Is p inside the surface? Ray-crossing parity, majority vote over six axis directions.

    The obvious test — compare p against the normal of the nearest face — is wrong on these
    meshes. Organ models have concave features (the gallbladder fossa, the renal hilum) and
    inconsistent winding, and near a concavity the nearest face's normal points somewhere
    unhelpful; that test reported the stomach 7 cm inside the liver where it is in fact 1 cm.
    Parity does not consult normals at all, so a mis-wound mesh cannot fool it.
    """
    votes = 0
    for d in _RAY_DIRS:
        n, o, travelled = 0, Vector(p) + d * 1e-6, 0.0
        while travelled < far:
            hit = tree.ray_cast(o, d, far - travelled)
            if hit[0] is None:
                break
            n += 1
            travelled += (hit[0] - o).length + 1e-6
            o = hit[0] + d * 1e-6
        votes += n % 2
    return votes >= 4


def _gap(a_objs, b_objs):
    """Closest approach between two surfaces, plus how much of a is inside b and how deep.

    Depth matters more than the inside-fraction: two organs that genuinely touch share a broad
    contact patch, so a large fraction of a's vertices can land a fraction of a millimetre on
    the wrong side of b's surface without anything being wrong. Real interpenetration shows up
    as depth, not as area.
    """
    import numpy as np
    tree = _bvh(b_objs)
    pts = triangles(a_objs).reshape(-1, 3)
    # deduplicate so a dense patch does not dominate the timing
    pts = np.unique(np.round(pts, 6), axis=0)
    d = []
    inside = 0
    depth = 0.0
    for p in pts:
        loc, _, _, dist = tree.find_nearest(Vector(p))
        if loc is None:
            continue
        d.append(dist)
        if _inside(tree, p):
            inside += 1
            depth = max(depth, dist)
    d = np.array(d)
    return d.min(), d.mean(), inside / max(len(d), 1), depth


def cmd_check(_args):
    """Anatomical plausibility of the four gap-filler organs against their HRA neighbours."""
    import numpy as np
    NEIGHBOURS = {
        "gallbladder": ["VH_M_Liver.glb"],
        "adrenal_l": ["VH_M_Kidney_L.glb"],
        "adrenal_r": ["VH_M_Kidney_R.glb"],
        "stomach": ["VH_M_Liver.glb", "VH_M_Lung.glb"],
    }
    for organ in sorted(TARGETS):
        cids, _ = TARGETS[organ]
        files = element_files(cids)
        clear()
        obj = import_bp3d(files, name=organ)
        Ta = triangles([obj])
        alo, ahi = bbox(Ta)
        ac = surface_centroid(Ta)
        print(f"\n[check] {organ}: centroid=({ac[0]:+.4f},{ac[1]:+.4f},{ac[2]:+.4f}) m  "
              f"z=[{alo[2]:+.4f},{ahi[2]:+.4f}] x=[{alo[0]:+.4f},{ahi[0]:+.4f}]")
        for glb in NEIGHBOURS[organ]:
            neigh = import_hra(glb)
            Tb = triangles(neigh)
            blo, bhi = bbox(Tb)
            bc = surface_centroid(Tb)
            gmin, gmean, frac, depth = _gap([obj], neigh)
            print(f"[check]   vs {glb:24s} centroid=({bc[0]:+.4f},{bc[1]:+.4f},{bc[2]:+.4f}) "
                  f"z=[{blo[2]:+.4f},{bhi[2]:+.4f}]")
            print(f"[check]     closest surfaces = {gmin * 100:.2f} cm, mean = {gmean * 100:.2f} cm, "
                  f"{frac * 100:.1f}% of {organ} vertices inside {glb} "
                  f"(max penetration {depth * 100:.2f} cm)")
            print(f"[check]     d(centroid) = dx {(ac[0] - bc[0]) * 100:+.2f} "
                  f"dy {(ac[1] - bc[1]) * 100:+.2f} dz {(ac[2] - bc[2]) * 100:+.2f} cm; "
                  f"vertical clearance top({organ})-bottom({glb}) = {(ahi[2] - blo[2]) * 100:+.2f} cm, "
                  f"bottom({glb})-top({organ}) = {(blo[2] - ahi[2]) * 100:+.2f} cm")
            for o in neigh:
                bpy.data.objects.remove(o, do_unlink=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        print(__doc__ or "see file header for usage")
        return
    cmd, rest = argv[0], argv[1:]
    {"place": cmd_place, "scene": cmd_scene, "fit": cmd_fit, "check": cmd_check}[cmd](rest)


if __name__ == "__main__":
    main()
