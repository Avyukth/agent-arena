# memory.py — paired hippocampal seahorses: two swept C-curves, swollen head, cream tail.
#
# WHY A BUILDER EXISTS
# --------------------
# assets/organs/memory.glb used to be an unreproducible orphan (no recipe, no script).
# Allen_M_Brain's hippocampal formation is anatomically a C-roll; without dentate it
# fails the naming test from the front. The silhouette that reads is simple enough
# to author deterministically: loft a C-path, swell the head, taper the tail, mirror.
#
# Run: Blender --background --python tools/blender/memory.py
#
# No RNG. Same constants → same mesh. Placed at the HRA medial-temporal site.
import math
import os
import sys
from mathutils import Vector
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neuro_lib import (
    add_loft, apply_body_transform, bm_with_color, count_tris,
    export_glb, hex_rgb, mesh_from_bm, render_look, clear_scene, join_objects,
)

HEAD = hex_rgb(0xC9A090)
BODY = hex_rgb(0xD4A08F)
TAIL = hex_rgb(0xE8DCC8)
VESSEL = hex_rgb(0x6B3A4D)

N = 32
SIDES = 10

# Key stations of one seahorse (anatomical left, cm): tail → body → head → snout.
# X lateral, −Y anterior, Z superior. Right side is x-mirrored.
KEYS = [
    Vector((0.85, 1.50, -2.80)),   # tail tip, medial-posterior-inferior
    Vector((1.70, 1.20, -1.90)),
    Vector((2.85, 0.40, -0.40)),
    Vector((3.70, -0.50, 1.10)),   # body, most lateral
    Vector((3.85, -1.40, 2.35)),   # head swell
    Vector((3.25, -1.20, 3.25)),
    Vector((2.55, -0.70, 3.95)),   # snout
]
KEY_R = [0.16, 0.30, 0.50, 0.62, 0.90, 0.48, 0.15]


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def seahorse(sign):
    """sign = +1 anatomical left (+x), -1 right. Units cm, Z superior, −Y anterior."""
    keys = [Vector((sign * p.x, p.y, p.z)) for p in KEYS]
    ext = [keys[0]] + keys + [keys[-1]]
    pts, radii = [], []
    n_seg = len(keys) - 1
    for i in range(N):
        u = i / (N - 1) * n_seg
        s = min(n_seg - 1, int(u))
        t = u - s
        p = catmull(ext[s], ext[s + 1], ext[s + 2], ext[s + 3], t)
        r = (1.0 - t) * KEY_R[s] + t * KEY_R[s + 1]
        pts.append(p)
        radii.append(r)
    return pts, radii


def inner_path(pts, sign, inset=0.22):
    return [p + Vector((-sign * inset, -0.08, 0.04)) for p in pts]


def paint_zones(bm, layer):
    """Head / body / tail by height so colour bands do not cut the loft."""
    zs = [v.co.z for v in bm.verts]
    lo, hi = min(zs), max(zs)
    span = hi - lo or 1.0
    rgba = {
        "tail": (TAIL[0], TAIL[1], TAIL[2], 1.0),
        "body": (BODY[0], BODY[1], BODY[2], 1.0),
        "head": (HEAD[0], HEAD[1], HEAD[2], 1.0),
    }
    for v in bm.verts:
        t = (v.co.z - lo) / span
        if t < 0.34:
            v[layer] = rgba["tail"]
        elif t < 0.70:
            v[layer] = rgba["body"]
        else:
            v[layer] = rgba["head"]


def main():
    clear_scene()
    bm, layer = bm_with_color()
    paths = []
    for sign in (1.0, -1.0):
        pts, radii = seahorse(sign)
        paths.append((pts, sign))
        add_loft(bm, layer, pts, radii, sides=SIDES, color=BODY, cap=True)
    paint_zones(bm, layer)
    for pts, sign in paths:
        vpts = inner_path(pts, sign)
        add_loft(bm, layer, vpts, [0.055] * len(vpts), sides=6, color=VESSEL, cap=True)
    obj = mesh_from_bm(bm, "memory")
    # HRA medial temporal lobe (Allen hippocampal formation sits at z ≈ 0.82 m).
    apply_body_transform(obj, (0.0, 0.0, 82.0))
    print(f"[memory] {count_tris(obj)} triangles")
    export_glb(obj, "memory.glb")
    render_look("/tmp/memory-look", views=4, vertex_color=True)


if __name__ == "__main__":
    main()
