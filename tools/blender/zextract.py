# zextract.py — pull organ groups out of the Z-Anatomy .blend into per-organ .glb files.
#
# WHY A SEPARATE STAGE. HRA and BodyParts3D ship one file per structure, so convert.py can name
# a file and be done. Z-Anatomy ships ONE 307 MB Startup.blend holding 4,569 named meshes in
# 1,944 collections, and opening it costs over a minute. So this runs ONCE, writes the organ
# groups out as ordinary .glb, and the existing convert.py pipeline then treats them exactly
# like any other reference model -- same recipes, same colouring, same budgets, same Draco.
#
#   Blender --background --python tools/blender/zextract.py -- <Startup.blend> <out_dir> [organ ...]
#
# Reads tools/blender/zspec.json. With no organ arguments, extracts every entry.
#
# THREE TRAPS, all paid for:
#
#  1. LABEL MARKERS. Objects whose name ends in ".j" are Z-Anatomy's annotation points and carry
#     ZERO triangles. Searching for "heart" returns ten of them and no geometry, which reads as
#     "there is no heart in this atlas". There is; it is split into named chambers.
#
#  2. "VENTRICLE" IS TWO DIFFERENT ORGANS. Left/Right ventricle are cardiac; Third/Fourth
#     ventricle are BRAIN cavities. A substring match on "ventricle" grafts brain ventricles into
#     the heart. Name matching here is EXACT by default for this reason; use "starts"/"contains"
#     only where the plural really is wanted.
#
#  3. LICENCE. Z-Anatomy is CC-BY-SA 4.0 overall, but two embedded third-party models are
#     NON-COMMERCIAL and must never ship: the inner ear (Univ. of Dundee, CC-BY-NC-SA 4.0) and
#     a kidney (Lissie Cowley, CC-BY-NC 4.0). NC_BLOCKLIST below drops them unconditionally --
#     it is not a recipe option and must not become one. We use HRA kidneys regardless.
import bpy, sys, os, json

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLEND = argv[0]
OUT_DIR = argv[1] if len(argv) > 1 else "refmodels/zanatomy/organs"
WANT = argv[2:]

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, "zspec.json")))

# Non-commercially-licensed structures. Dropped before anything else looks at the scene.
NC_BLOCKLIST = ["kidney", "cochlea", "vestibule", "semicircular", "inner ear", "utricle",
                "saccule", "endolymph", "perilymph", "spiral organ", "scala "]


def tris(o):
    try:
        return sum(len(p.vertices) - 2 for p in o.data.polygons)
    except Exception:
        return 0


def is_nc(name):
    low = name.lower()
    return any(b in low for b in NC_BLOCKLIST)


def collect(spec, all_meshes, by_collection):
    """Resolve one organ spec to a list of objects."""
    picked = {}
    for cname in spec.get("collections", []):
        for o in by_collection.get(cname, []):
            picked[o.name] = o
    for n in spec.get("names", []):
        o = bpy.data.objects.get(n)
        if o is not None and o.type == "MESH":
            picked[o.name] = o
        else:
            print(f"[zx]   MISSING exact name: {n!r}")
    for pat in spec.get("contains", []):
        p = pat.lower()
        for o in all_meshes:
            if p in o.name.lower():
                picked[o.name] = o
    for pat in spec.get("exclude", []):
        p = pat.lower()
        for name in [k for k in picked if p in k.lower()]:
            del picked[name]
    # Label markers carry no geometry; keeping them adds empty objects to the export.
    return [o for o in picked.values() if tris(o) > 0 and not is_nc(o.name)]


def deselect_all(all_meshes):
    """TRAP 4, and it silently corrupts every organ after the first in a batch.

    "$(bpy.ops.object.select_all(action="DESELECT"))" only clears objects the view layer can
    actually see. Z-Anatomy keeps most of its 1,944 collections hidden, so objects selected via
    "$(o.select_set(True))" are NOT cleared by the operator -- they stay selected and are exported
    again with the next organ, accumulating as the batch goes on.

    Observed before this fix, extracting skeleton, hands, heart, lungs in one run:
      z_hands   60 objects + 23 intervertebral discs
      z_heart    5 objects + 23 intervertebral discs
      z_lungs    6 objects + 23 discs + all 5 heart parts
    A lungs organ containing a heart and a spine, with nothing in the log to show it. The orders
    tell agents to batch, so this hits everyone who follows them.

    Clearing through the data API instead reaches the hidden objects too.
    """
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_meshes:
        try:
            o.select_set(False)
        except RuntimeError:
            pass       # genuinely not in the view layer; it cannot be exported either


def bounds(objs):
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    return lo, hi


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(BLEND))
    all_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    by_collection = {c.name: [o for o in c.all_objects if o.type == "MESH"]
                     for c in bpy.data.collections}
    dropped = [o.name for o in all_meshes if is_nc(o.name)]
    print(f"[zx] scene: {len(all_meshes)} meshes; NC-blocked: {len(dropped)}")
    for n in dropped[:12]:
        print(f"[zx]   blocked (non-commercial): {n}")

    os.makedirs(os.path.abspath(OUT_DIR), exist_ok=True)
    organs = WANT or [k for k in SPEC if not k.startswith("_")]

    for organ in organs:
        spec = SPEC.get(organ)
        if spec is None:
            print(f"[zx] {organ}: no spec"); continue
        objs = collect(spec, all_meshes, by_collection)
        if not objs:
            print(f"[zx] {organ}: NOTHING SELECTED"); continue
        lo, hi = bounds(objs)
        n_tris = sum(tris(o) for o in objs)
        print(f"[zx] {organ}: {len(objs)} objects, {n_tris} tris  "
              f"centre=({(lo[0]+hi[0])/2:+.3f},{(lo[1]+hi[1])/2:+.3f},{(lo[2]+hi[2])/2:+.3f}) "
              f"size=({hi[0]-lo[0]:.3f},{hi[1]-lo[1]:.3f},{hi[2]-lo[2]:.3f})")

        deselect_all(all_meshes)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        out = os.path.join(os.path.abspath(OUT_DIR), f"{organ}.glb")
        bpy.ops.export_scene.gltf(
            filepath=out, export_format="GLB", use_selection=True,
            export_apply=True, export_normals=True, export_texcoords=False,
            # export_yup stays TRUE (the glTF default). Writing Blender's Z-up into a file that
            # declares Y-up would make the importer rotate it again on the way back in, and the
            # organ would arrive on its side -- the same class of bug as the BodyParts3D importer
            # rotation. A standards-conformant round trip preserves the coordinates exactly.
            export_materials="NONE", export_yup=True,
        )
        selected = [o for o in all_meshes if o.select_get()]
        if len(selected) != len(objs):
            extra = sorted({o.name for o in selected} - {o.name for o in objs})
            print(f"[zx] {organ}: SELECTION LEAK -- {len(selected)} selected vs {len(objs)} "
                  f"picked; strays: {extra[:8]}")
        print(f"[zx] {organ}: wrote {out} ({os.path.getsize(out)} bytes)")


main()
