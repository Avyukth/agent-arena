# z_register.py — put Z-Anatomy structures into the HRA body frame.
#
# THE CONSTRAINT
# --------------
# Every organ on the page has to live inside ONE body. The HRA (HuBMAP Human Reference Atlas)
# glTF models already satisfy that: one 1.83 m male frame, metres, origin at mid-body, Z-up once
# Blender has imported them. Z-Anatomy is the only free source for the structures neither HRA nor
# BodyParts3D models — the thyroid gland above all — but it ships its own frame, with the origin
# down at the feet. This file is the one place that knows how to reconcile the two.
#
# WHAT THE TRANSFORM ACTUALLY IS
# ------------------------------
# Derived, not assumed — see `fit` below and anatomy/Z-REGISTRATION.md:
#
#     hra_metres = z_metres + Z_ORIGIN_IN_HRA
#
# No scale. No rotation. Z-Anatomy is already metres, already Z-up, already +X = subject's left
# and +Y = posterior — the same handed convention HRA uses, verified on organs whose sidedness is
# unambiguous (spleen and descending colon at +X in both, ascending colon and liver at -X in both,
# thymus anterior and spinal cord posterior in both). Unlike the BodyParts3D case there is no
# importer rotation to undo either, because the geometry arrives through a .blend or through a
# standards-conformant glTF round trip rather than through Wavefront's Y-up guess.
#
# HOW MANY OF THE SEVEN PARAMETERS ARE REAL
# -----------------------------------------
# One. A free 7-DOF similarity fit over eleven paired organs asks for scale 0.994 and a 4.5-degree
# rotation, and BOTH are noise:
#   * they cut the sum of squared error by 2.5% for four extra parameters — F(4,26) = 0.17, which
#     is worse than the ~13% four free parameters would buy from pure chance;
#   * leave-one-out swings the rotation between 3.0 and 22.0 degrees (drop the spleen alone and it
#     nearly quintuples) and the scale between 0.970 and 1.015;
#   * the rotation it wants is 96% about the body's long axis, which is the one direction the
#     fiducials cannot see: the cloud is 81 cm tall but 13 cm wide, so spinning it about Z costs
#     the solver almost nothing.
# Of the three translation components only the vertical one is genuinely measured. The x and y
# terms come out at 0.3 mm and 1.2 mm against per-axis standard errors of 4.3 mm and 6.6 mm — that
# is zero. Callers may treat this as a pure vertical shift of -0.7911 m; the committed constant
# keeps the raw least-squares values only so that `fit` reproduces them exactly.
#
# HOW MUCH TO TRUST IT
# --------------------
# Residual 3.52 cm RMS, 3.13 cm median, 7.38 cm max (the colon) over eleven paired organs. That
# floor is anatomical, not numerical: two different cadavers. Leave-one-out moves the offset by at
# most 0.74 cm and swapping the surface-centroid estimator for bounding-box centres moves it by
# 0.26 cm, so the offset itself is solid to well under a centimetre — the 3.5 cm is scatter
# between two men's viscera, and driving it down would mean fitting one to the other. Good enough
# to place a structure in the right compartment against the right neighbour; NOT good enough for
# anything that needs surface contact to be exact. `check` measures the cost of that directly: the
# thyroid gland lands symmetric on the midline, 0.4 cm off HRA's laryngeal cartilages — but 1.7 cm
# clear of the trachea it ought to be wrapping, because the two cadavers' necks differ by 2.7 cm
# (measured against the trachea, which both atlases model and neither fiducial used).
#
# FOUR TRAPS, all paid for
#   1. LABEL MARKERS. Objects whose name ends in ".j" are Z-Anatomy's annotation points and carry
#      ZERO triangles. Searching for "heart" returns ten of them and no geometry, which reads as
#      "there is no heart in this atlas". There is; it is split into named chambers.
#   2. "VENTRICLE" IS TWO DIFFERENT ORGANS. Left/Right ventricle are cardiac; Third/Fourth
#      ventricle are BRAIN cavities. Every name list here is EXACT for that reason.
#   3. LICENCE. Z-Anatomy is CC-BY-SA 4.0 overall, but two embedded third-party models are
#      NON-COMMERCIAL and must never ship: the inner ear (Univ. of Dundee, CC-BY-NC-SA 4.0) and a
#      kidney (Lissie Cowley, CC-BY-NC 4.0). NC_BLOCKLIST below drops them unconditionally, and
#      the kidney is excluded from the fiducial set even though both atlases have one.
#   4. MODIFIERS ARE THE GEOMETRY. 1308 Z-Anatomy meshes carry a Solidify, 1241 a Subsurf and 42 a
#      Mirror; `Thyroid gland` is one of the mirrored ones, so its stored mesh is 125 triangles of
#      RIGHT LOBE ONLY, sitting entirely at negative x. Read `object.data` and you measure half a
#      gland and conclude the atlas has a lopsided thyroid. load_from_blend below bakes the
#      evaluated mesh, which is also what zextract.py's export_apply=True ships.
#
# DETERMINISM
# -----------
# No clocks, no RNG, no dict-order dependence: every name list is a literal, every iteration is
# over a sorted sequence, and the linear algebra is a closed-form SVD. Re-running `fit` on the
# same inputs reproduces the constants below bit for bit.
#
# USAGE
#   Blender --background --python tools/blender/z_register.py -- place <glb>...
#       import already-extracted Z-Anatomy .glb files into the HRA frame; print where they landed
#   Blender --background --python tools/blender/z_register.py -- scene <out.glb> \
#           [--z <glb>...] [--zobj <exact object name>...] [--hra <glb>...]
#       build a mixed scene (Z-Anatomy red, HRA blue) and export it, so tools/blender/preview.py
#       can render it and a human can LOOK at the result
#   Blender --background --python tools/blender/z_register.py -- fit
#       re-derive the transform from the paired-organ fiducials; print residuals and the DOF test
#   Blender --background --python tools/blender/z_register.py -- check
#       measure the out-of-sample structures (thyroid gland, trachea, gallbladder, stomach)
#       against their HRA neighbours and print the gaps in centimetres
#
#   `fit`, `check` and `--zobj` open the 307 MB Startup.blend, which costs over a minute. Each
#   command opens it at most once; batch your work accordingly.

import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Same problem, same helpers: BodyParts3D was registered against the identical HRA frame with the
# identical estimator, so the measurement code is shared rather than forked.
from bp3d_register import (  # noqa: E402
    ANATOMY, HRA_DIR, _gap, _tint, bbox, surface_centroid, triangles,
    BP3D_TINT as Z_TINT, HRA_TINT,
)

# --------------------------------------------------------------------------------------------
# The transform.
# --------------------------------------------------------------------------------------------

# Both atlases are metres and both claim an adult male reference body. Fitting scale as a free
# parameter gives 0.994, which is 0.5 cm over the fiducial cloud's 0.8 m height — an order of
# magnitude below the 3.5 cm residual floor — and leave-one-out spreads it over 0.970..1.015.
# Independent evidence (per-organ bounding-box diagonal ratios, median 1.05) does not even agree
# with the fit's direction. Unity is the only value the data supports.
Z_TO_HRA_SCALE = 1.0

# Where the Z-Anatomy origin sits in the HRA frame, in metres. Least-squares over eleven paired
# organs with scale and rotation fixed as above. The x and y terms are the raw least-squares
# output and are indistinguishable from zero (see the header); only the -0.7911 m is measured.
Z_ORIGIN_IN_HRA = (0.0003, -0.0012, -0.7911)

# Non-commercially-licensed structures, dropped before anything else looks at the scene. Same list
# as tools/blender/zextract.py. It is not a recipe option and must not become one.
NC_BLOCKLIST = ("kidney", "cochlea", "vestibule", "semicircular", "inner ear", "utricle",
                "saccule", "endolymph", "perilymph", "spiral organ", "scala ")

ZBLEND = os.path.normpath(os.path.join(
    ANATOMY, "refmodels", "zanatomy", "Z-Anatomy", "Startup.blend"))


def z_to_hra() -> Matrix:
    """4x4 taking Z-Anatomy coordinates (m) to HRA world coordinates (m)."""
    return Matrix.Translation(Vector(Z_ORIGIN_IN_HRA)) @ Matrix.Scale(Z_TO_HRA_SCALE, 4)


def is_nc(name):
    low = name.lower()
    return any(b in low for b in NC_BLOCKLIST)


def import_z(paths, name=None):
    """Import extracted Z-Anatomy .glb files already placed in the HRA frame; return one object.

    This is the helper the asset pipeline wants: hand it whatever tools/blender/zextract.py wrote
    and the geometry comes back in the same frame as every HRA model, ready to join a scene.
    glTF is written and read Y-up at both ends, so the round trip is exact and there is no
    importer rotation to undo.
    """
    before = set(bpy.context.scene.objects)
    for p in sorted(paths):
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(p))
    # Empties are collected too, not just meshes: the glTF importer builds a node hierarchy, and
    # the transform has to be applied to the roots of it (see _register).
    fresh = [o for o in bpy.context.scene.objects
             if o not in before and not (o.type == "MESH" and is_nc(o.name))]
    _register(fresh)
    return _join([o for o in fresh if o.type == "MESH"], name)


def load_from_blend(names):
    """Open Startup.blend, keep only the named objects, and register them into the HRA frame.

    Returns {object name: object}. Names are matched EXACTLY (trap 2) and NC-blocked structures
    are refused outright (trap 3). This wipes the current scene — it is a file open, not an
    import — so do every Z-Anatomy measurement in one pass after calling it.

    The evaluated mesh is baked in (trap 4) and the survivors are relinked into the master
    collection, because Z-Anatomy hides most of its objects and excludes whole collections from
    the view layer, and anything an operator touches later has to be visible to it.
    """
    wanted = {n for n in names if not is_nc(n)}
    bpy.ops.wm.open_mainfile(filepath=ZBLEND)
    keep = {}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.name in wanted and o.type == "MESH":
            keep[o.name] = o
    for n in sorted(wanted - set(keep)):
        print(f"[z] MISSING exact name: {n!r}")
    for o in [o for o in bpy.data.objects if o.name not in keep]:
        bpy.data.objects.remove(o, do_unlink=True)

    dg = bpy.context.evaluated_depsgraph_get()
    for n in sorted(keep):
        o = keep[n]
        o.data = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        for c in list(o.users_collection):
            c.objects.unlink(o)
        bpy.context.scene.collection.objects.link(o)
        o.hide_viewport = False
        o.hide_render = False
        o.hide_set(False)
    _register([keep[n] for n in sorted(keep)])
    return keep


def _register(objs):
    """Apply the registration transform to freshly loaded Z-Anatomy objects.

    Only the ROOTS of the hierarchy are moved. A child inherits its parent's transform, so setting
    matrix_world on both applies the shift twice — and it does so invisibly, because Blender's
    matrix_world setter reads the parent's not-yet-updated matrix and back-solves a local matrix
    that is correct at the instant it is written and wrong once the parent's move propagates. A
    Z-Anatomy .glb imported this way came out 79 cm too tall in Z and exactly right in X and Y —
    that is the signature to look for, since only the axis the transform touches gets doubled.
    """
    group = set(objs)
    M = z_to_hra()
    for o in sorted(objs, key=lambda o: o.name):
        if o.parent in group:
            continue
        o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update()
    return objs


def _join(objs, name):
    """Join mesh objects into one and name it. Sorted so the join target never depends on import
    order — a joined mesh's vertex order follows the active object."""
    if not objs:
        return None
    objs = sorted(objs, key=lambda o: o.name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    if name:
        obj.name = name
    return obj


# --------------------------------------------------------------------------------------------
# Provenance: which Z-Anatomy objects pair with which HRA parts.
#
# Both sides are named explicitly rather than taken whole-file, because "the liver" is not the
# same set of surfaces in the two atlases. HRA's liver model carries impressions, ligaments and a
# capsule that Z-Anatomy has no counterpart for; HRA's lung model carries the larynx and the whole
# bronchial tree, which would drag a lung centroid up into the neck. Pairing parenchyma against
# parenchyma is what makes the two centroids mean the same thing.
# --------------------------------------------------------------------------------------------

# fiducial -> (Z-Anatomy object names, HRA .glb, HRA part names)
FIDUCIALS = {
    # Deep grey matter and the ventricular system, not the whole parcellated brain: both atlases
    # subdivide the cortex differently, so an all-parcels centroid measures the tessellation
    # rather than the anatomy. These structures are unambiguous and 1:1 in both.
    "brain_deep": (
        ["Amygdaloid body.l", "Amygdaloid body.r", "Caudate nucleus.l", "Caudate nucleus.r",
         "Corpus callosum", "Globus pallidus.l", "Globus pallidus.r", "Hippocampus.l",
         "Hippocampus.r", "Lateral ventricle.l", "Lateral ventricle.r", "Putamen.l", "Putamen.r",
         "Thalamus.l", "Thalamus.r"],
        "Allen_M_Brain.glb",
        ["Allen_amygdaloid_complex_L", "Allen_amygdaloid_complex_R",
         "Allen_anterior_horn_of_lateral_ventricle_L", "Allen_anterior_horn_of_lateral_ventricle_R",
         "Allen_atrium_of_lateral_ventricle_L", "Allen_atrium_of_lateral_ventricle_R",
         "Allen_body_of_caudate_L", "Allen_body_of_caudate_R",
         "Allen_body_of_hippocampus_L", "Allen_body_of_hippocampus_R",
         "Allen_body_of_lateral_ventricle_L", "Allen_body_of_lateral_ventricle_R",
         "Allen_corpus_callosum_L", "Allen_corpus_callosum_R",
         "Allen_external_segment_of_globus_pallidus_L",
         "Allen_external_segment_of_globus_pallidus_R",
         "Allen_head_of_caudate_L", "Allen_head_of_caudate_R",
         "Allen_head_of_hippocampus_L", "Allen_head_of_hippocampus_R",
         "Allen_inferior_horn_of_lateral_ventricle_L",
         "Allen_inferior_horn_of_lateral_ventricle_R",
         "Allen_internal_segment_of_globus_pallidus_L",
         "Allen_internal_segment_of_globus_pallidus_R",
         "Allen_posterior_horn_of_lateral_ventricle_L",
         "Allen_posterior_horn_of_lateral_ventricle_R",
         "Allen_posteroventral_putamen_L", "Allen_posteroventral_putamen_R",
         "Allen_putamen_L", "Allen_putamen_R",
         "Allen_tail_of_caudate_L", "Allen_tail_of_caudate_R",
         "Allen_tail_of_hippocampus_L", "Allen_tail_of_hippocampus_R",
         "Allen_thalamus_L", "Allen_thalamus_R"]),
    "thymus": (
        ["Left lobe of thymus", "Right lobe of thymus"],
        "VH_M_Thymus.glb", ["VH_M_thymus_lobe_L", "VH_M_thymus_lobe_R"]),
    # HRA's parenchyma is the eighteen bronchopulmonary segments; the airway tree and the laryngeal
    # cartilages in the same file are excluded so this matches Z-Anatomy's five lobes.
    "lungs": (
        ["Inferior lobe of left lung", "Inferior lobe of right lung", "Middle lobe of right lung",
         "Superior lobe of left lung", "Superior lobe of right lung"],
        "VH_M_Lung.glb", ["*bronchopulmonary_segment", "VH_M_right_posterior_basal"]),
    # Chambers only on both sides. Z-Anatomy has no interventricular septum object and models the
    # valve leaflets separately; the four chambers are the set both atlases agree on.
    "heart": (
        ["Left atrium", "Left ventricle", "Right atrium", "Right ventricle"],
        "VH_M_Heart.glb", ["VH_M_heart_left_ventricle", "VH_M_heart_right_ventricle",
                           "VH_M_left_cardiac_atrium", "VH_M_right_cardiac_atrium"]),
    # Couinaud segments on both sides: the one liver decomposition the two atlases share.
    "liver": (
        ["Anterior lateral segment of liver (VI)", "Anterior medial segment of liver (V)",
         "Left anterior lateral segment of liver (III)", "Left medial segment of liver (IV)",
         "Left posterior lateral segment of liver (II)", "Posterior lateral segment of liver (VII)",
         "Posterior medial segment of liver (VIII)", "Posterior segment of liver (I)"],
        "VH_M_Liver.glb", ["VH_M_caudate_lobe_of_liver", "VH_M_left_anterolateral_segment",
                           "VH_M_left_inferomedial_segment", "VH_M_left_posterolateral_segment",
                           "VH_M_left_superiomedial_segment", "VH_M_right_anteroinferior_segment",
                           "VH_M_right_anterosuperior_segment", "VH_M_right_posteroinferior_segment",
                           "VH_M_right_posterosuperior_segment"]),
    "spleen": (["Spleen"], "VH_M_Spleen.glb", ["*"]),
    "pancreas": (["Pancreas"], "VH_M_Pancreas.glb", ["*"]),
    # Z-Anatomy models no jejunum or ileum, so the small intestine is paired at the duodenum only.
    "duodenum": (
        ["Duodenum"], "VH_M_Small_Intestine.glb",
        ["VH_M_duodenum_ascending", "VH_M_duodenum_descending", "VH_M_duodenum_horizonal",
         "VH_M_duodenum_superior"]),
    # Z-Anatomy models no caecum, appendix or rectum; HRA's are excluded to match.
    "colon": (
        ["Ascending colon", "Descending colon", "Sigmoid colon", "Transverse colon"],
        "SBU_M_Intestine_Large.glb",
        ["VH_M_ascending_colon", "VH_M_descending_colon", "VH_M_hepatic_flexure_of_colon",
         "VH_M_sigmoid_colon", "VH_M_splenic_flexure_of_colon", "VH_M_transverse_colon"]),
    "bladder": (["Urinary bladder"], "VH_M_Urinary_Bladder.glb", ["*"]),
    "prostate": (["Prostate"], "VH_M_Prostate.glb", ["*"]),
}

# Structures deliberately NOT used to fit anything, so that `check` is an out-of-sample test.
# organ -> (Z-Anatomy object names, [(HRA .glb, HRA part names, what should be true)])
TARGETS = {
    # The prize: neither HRA nor BodyParts3D models a thyroid gland. It must wrap the front of the
    # trachea just below the larynx, under the mandible and above the aortic arch and thymus.
    "thyroid_gland": (
        ["Thyroid gland"],
        [("VH_M_Lung.glb", ["VH_M_trachea", "VH_M_tracheal_cartilage"], "wraps the trachea"),
         ("VH_M_Lung.glb", ["VH_M_thyroid_cartilage", "VH_M_cricoid_cartilage"],
          "sits just below the laryngeal cartilages"),
         ("VH_M_Thymus.glb", ["*"], "well above the thymus")]),
    # Must sit in the gallbladder fossa on the inferior surface of the right liver lobe.
    "gallbladder": (
        ["Gallbladder"],
        [("VH_M_Liver.glb", ["*"], "in the fossa on the liver's inferior surface")]),
    # The control. The trachea is modelled by BOTH atlases and was kept out of the fit (the lung
    # fiducial uses only the eighteen bronchopulmonary segments), so registered-Z against HRA is a
    # like-for-like out-of-sample test in the neck — which is where the thyroid has to land.
    "trachea": (
        ["Trachea"],
        [("VH_M_Lung.glb", ["VH_M_trachea", "VH_M_tracheal_cartilage"],
          "should coincide with HRA's own trachea")]),
    # Must sit under the left hemidiaphragm, medial to the spleen, left of the liver.
    "stomach": (
        ["Stomach"],
        [("VH_M_Liver.glb", ["*"], "right of / behind the left liver lobe"),
         ("VH_M_Spleen.glb", ["*"], "medial to the spleen")]),
}


# --------------------------------------------------------------------------------------------
# Measurement helpers.
# --------------------------------------------------------------------------------------------

def wipe():
    """Remove every object. Used instead of the select-all/delete idiom because Z-Anatomy hides
    most of its objects and excludes whole collections from the view layer, and operators skip
    what the view layer cannot see."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def import_hra_parts(glb, patterns):
    """Import an HRA .glb and keep only the parts named by `patterns`.

    A pattern is an exact part name, "*" for the whole file, or a leading-"*" suffix match (the
    eighteen bronchopulmonary segments are otherwise eighteen literals for no gain).
    """
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HRA_DIR, glb))
    fresh = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    if patterns == ["*"]:
        return sorted(fresh, key=lambda o: o.name)
    exact = {p for p in patterns if not p.startswith("*")}
    suffix = tuple(p[1:] for p in patterns if p.startswith("*"))
    keep, drop = [], []
    for o in fresh:
        (keep if (o.name in exact or (suffix and o.name.endswith(suffix))) else drop).append(o)
    for o in drop:
        bpy.data.objects.remove(o, do_unlink=True)
    got = {o.name for o in keep}
    for n in sorted(exact - got):
        print(f"[z] MISSING HRA part: {glb}:{n!r}")
    return sorted(keep, key=lambda o: o.name)


def centroid_of(objs):
    return surface_centroid(triangles(objs))


def umeyama(A, B, with_scale, with_rot):
    """Closed-form least-squares similarity A -> B. Returns (scale, R, t).

    Umeyama's reflection guard matters here: with only eleven noisy points a bare SVD will happily
    return a mirror, which would swap the body's left and right and still look like a good fit.
    """
    import numpy as np
    ca, cb = A.mean(0), B.mean(0)
    X, Y = A - ca, B - cb
    if with_rot:
        U, S, Vt = np.linalg.svd(X.T @ Y / len(A))
        D = np.diag([1.0, 1.0, float(np.sign(np.linalg.det(U @ Vt)))])
        R = (U @ D @ Vt).T
        s = float((S * np.diag(D)).sum() / (X ** 2).sum() * len(A)) if with_scale else 1.0
    else:
        R = np.eye(3)
        s = float((X * Y).sum() / (X * X).sum()) if with_scale else 1.0
    return s, R, cb - s * R @ ca


def residuals(A, B, s, R, t):
    import numpy as np
    return np.linalg.norm((s * (R @ A.T).T) + t - B, axis=1) * 100.0


# --------------------------------------------------------------------------------------------
# Commands.
# --------------------------------------------------------------------------------------------

def cmd_place(args):
    """Import extracted Z-Anatomy .glb files into the HRA frame and say where they landed."""
    wipe()
    label = os.path.splitext(os.path.basename(sorted(args)[0]))[0] if args else "zanatomy"
    if len(args) > 1:
        label += f"+{len(args) - 1}"
    obj = import_z(args, name=label)
    if obj is None:
        print("[z] nothing imported")
        return
    T = triangles([obj])
    lo, hi = bbox(T)
    c = surface_centroid(T)
    print(f"[z] {obj.name}: centroid=({c[0]:+.4f},{c[1]:+.4f},{c[2]:+.4f}) m  "
          f"bbox=({lo[0]:+.4f},{lo[1]:+.4f},{lo[2]:+.4f})..({hi[0]:+.4f},{hi[1]:+.4f},{hi[2]:+.4f})")


def cmd_scene(args):
    """Export a mixed scene: registered Z-Anatomy in red, HRA in blue, so a human can look."""
    out = args[0]
    mode, zglb, zobj, hra = None, [], [], []
    for a in args[1:]:
        if a in ("--z", "--zobj", "--hra"):
            mode = {"--z": zglb, "--zobj": zobj, "--hra": hra}[a]
        elif mode is not None:
            mode.append(a)
    # The .blend open wipes the scene, so it has to happen before anything is imported.
    if zobj:
        objs = list(load_from_blend(zobj).values())
        _tint(objs, Z_TINT)
    else:
        wipe()
    if zglb:
        obj = import_z(zglb, name="zanatomy")
        if obj is not None:
            _tint([obj], Z_TINT)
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
    print(f"[z] wrote {out}  (red = Z-Anatomy, blue = HRA)")


def cmd_fit(_args):
    """Re-derive the transform from the paired organs, then test whether 7 DOF are justified."""
    import numpy as np

    # One .blend open for every Z-Anatomy centroid; HRA is imported afterwards into the wiped
    # scene. Doing it the other way round would throw the HRA geometry away.
    names = sorted(FIDUCIALS)
    want = sorted({n for k in names for n in FIDUCIALS[k][0]})
    zobjs = load_from_blend(want)
    # load_from_blend hands geometry back already registered, which is what every other caller
    # wants but not what a fit wants: solving for the transform requires the RAW Z-Anatomy
    # coordinates, so the committed transform is undone here before the solver ever sees them.
    unregister = z_to_hra().inverted()
    zc = {}
    for k in names:
        objs = [zobjs[n] for n in sorted(FIDUCIALS[k][0]) if n in zobjs]
        if objs:
            zc[k] = np.array(unregister @ Vector(centroid_of(objs)))

    rows = []
    for k in names:
        if k not in zc:
            print(f"[fit] skip {k}: no Z-Anatomy geometry")
            continue
        wipe()
        objs = import_hra_parts(FIDUCIALS[k][1], FIDUCIALS[k][2])
        if not objs:
            print(f"[fit] skip {k}: no HRA geometry")
            continue
        b = centroid_of(objs)
        a = zc[k]
        rows.append((k, a, b))
        p = np.array(z_to_hra() @ Vector(a))
        print(f"[fit] {k:11s} raw z=({a[0]:+.4f},{a[1]:+.4f},{a[2]:+.4f}) -> registered "
              f"({p[0]:+.4f},{p[1]:+.4f},{p[2]:+.4f})   hra=({b[0]:+.4f},{b[1]:+.4f},{b[2]:+.4f})")
    if len(rows) < 5:
        print("[fit] not enough fiducials")
        return

    A = np.array([r[1] for r in rows])
    B = np.array([r[2] for r in rows])
    fits = {}
    for tag, ws, wr in (("7-DOF scale+rot+trans", True, True),
                        ("6-DOF rot+trans", False, True),
                        ("4-DOF scale+trans", True, False),
                        ("3-DOF trans only", False, False)):
        s, R, t = umeyama(A, B, ws, wr)
        r = residuals(A, B, s, R, t)
        fits[tag] = (s, R, t, r)
        ang = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
        print(f"\n[fit] {tag}: scale={s:.5f} rot={ang:.3f} deg "
              f"t=({t[0]:+.4f},{t[1]:+.4f},{t[2]:+.4f})  "
              f"RMS={np.sqrt((r ** 2).mean()):.2f} median={np.median(r):.2f} max={r.max():.2f} cm")

    s3, R3, t3, r3 = fits["3-DOF trans only"]
    print(f"\n[fit] ADOPTED Z_ORIGIN_IN_HRA = ({t3[0]:+.4f}, {t3[1]:+.4f}, {t3[2]:+.4f})  "
          f"(shift from the committed constant: "
          f"{np.linalg.norm(t3 - np.array(Z_ORIGIN_IN_HRA)) * 100:.2f} cm)")
    for (k, _, _), v in zip(rows, r3):
        print(f"[fit]   {k:11s} residual = {v:5.2f} cm")

    # Is the extra freedom real? Four extra parameters over 3*N observations would cut the SSE by
    # about 4/(3N-3) purely by chance; F says whether they did better than that.
    e3 = (r3 ** 2).sum()
    e7 = (fits["7-DOF scale+rot+trans"][3] ** 2).sum()
    dof = 3 * len(rows) - 7
    F = ((e3 - e7) / 4.0) / (e7 / dof)
    print(f"\n[fit] 7-DOF vs 3-DOF: SSE cut {100 * (1 - e7 / e3):.1f}%  F(4,{dof})={F:.3f}  "
          f"(chance alone buys ~{100 * 4.0 / (3 * len(rows) - 3):.1f}%)")

    # A parameter you cannot reproduce when one organ is removed was never measured.
    print("[fit] leave-one-out:")
    for i, (k, _, _) in enumerate(rows):
        keep = [j for j in range(len(rows)) if j != i]
        s7, R7, _ = umeyama(A[keep], B[keep], True, True)
        _, _, ti = umeyama(A[keep], B[keep], False, False)
        ang = np.degrees(np.arccos(np.clip((np.trace(R7) - 1) / 2, -1, 1)))
        print(f"[fit]   drop {k:11s} 3-DOF t moves {np.linalg.norm(ti - t3) * 100:5.2f} cm | "
              f"7-DOF scale={s7:.5f} rot={ang:5.2f} deg")

    sd = ((A + t3) - B).std(axis=0, ddof=1)
    print(f"[fit] per-axis residual SD = ({sd[0] * 100:.2f}, {sd[1] * 100:.2f}, "
          f"{sd[2] * 100:.2f}) cm; standard error on t = "
          f"({sd[0] / len(rows) ** 0.5 * 100:.2f}, {sd[1] / len(rows) ** 0.5 * 100:.2f}, "
          f"{sd[2] / len(rows) ** 0.5 * 100:.2f}) cm")
    ext = A.max(0) - A.min(0)
    print(f"[fit] fiducial cloud extent = ({ext[0]:.3f}, {ext[1]:.3f}, {ext[2]:.3f}) m — "
          f"a rotation about Z is {ext[2] / max(ext[0], ext[1]):.1f}x less constrained than "
          f"one about X or Y")


def cmd_check(_args):
    """Out-of-sample plausibility: structures that were NOT fiducials, against HRA neighbours."""
    names = sorted(TARGETS)
    want = sorted({n for k in names for n in TARGETS[k][0]})
    zobjs = load_from_blend(want)
    # The Z-Anatomy targets stay in the scene for the whole command; only the HRA neighbour of the
    # moment is imported and then removed, because the BVH gap test needs both surfaces at once.
    zparts = {k: [zobjs[n] for n in sorted(TARGETS[k][0]) if n in zobjs] for k in names}

    for k in names:
        if not zparts[k]:
            print(f"[check] {k}: NO GEOMETRY")
            continue
        Ta = triangles(zparts[k])
        alo, ahi = bbox(Ta)
        ac = surface_centroid(Ta)
        print(f"\n[check] {k}: centroid=({ac[0]:+.4f},{ac[1]:+.4f},{ac[2]:+.4f}) m  "
              f"x=[{alo[0]:+.4f},{ahi[0]:+.4f}] y=[{alo[1]:+.4f},{ahi[1]:+.4f}] "
              f"z=[{alo[2]:+.4f},{ahi[2]:+.4f}]")
        for glb, parts, claim in TARGETS[k][1]:
            neigh = import_hra_parts(glb, parts)
            if not neigh:
                continue
            Tb = triangles(neigh)
            blo, bhi = bbox(Tb)
            bc = surface_centroid(Tb)
            gmin, gmean, frac, depth = _gap(zparts[k], neigh)
            label = glb if parts == ["*"] else f"{glb}:{parts[0]}..."
            print(f"[check]   vs {label:44s} ({claim})")
            print(f"[check]     neighbour centroid=({bc[0]:+.4f},{bc[1]:+.4f},{bc[2]:+.4f}) "
                  f"x=[{blo[0]:+.4f},{bhi[0]:+.4f}] z=[{blo[2]:+.4f},{bhi[2]:+.4f}]")
            print(f"[check]     closest surfaces = {gmin * 100:.2f} cm, mean = {gmean * 100:.2f} cm, "
                  f"{frac * 100:.1f}% of {k} inside (max penetration {depth * 100:.2f} cm)")
            print(f"[check]     d(centroid) = dx {(ac[0] - bc[0]) * 100:+.2f} "
                  f"dy {(ac[1] - bc[1]) * 100:+.2f} dz {(ac[2] - bc[2]) * 100:+.2f} cm; "
                  f"bottom({k})-top(neigh) = {(alo[2] - bhi[2]) * 100:+.2f} cm, "
                  f"top({k})-bottom(neigh) = {(ahi[2] - blo[2]) * 100:+.2f} cm")
            for o in neigh:
                bpy.data.objects.remove(o, do_unlink=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        print("see the file header for usage")
        return
    cmd, rest = argv[0], argv[1:]
    {"place": cmd_place, "scene": cmd_scene, "fit": cmd_fit, "check": cmd_check}[cmd](rest)


if __name__ == "__main__":
    main()
