# fitcheck.py — does the skeleton actually fit inside the skin envelope?
#
# ANATOMY-REFERENCE section 14 ends with a fit check ("every organ position stays >= 1.5 cm
# inside this shell") and section 15 makes the containment an assembly truth. A render cannot
# show it: the skin is opaque in the preview and the ribcage is behind it. So measure it.
#
# For every skeleton vertex, walk up the skin's rings to the same y and compare the point
# against that cross-section. Reports the worst breach per region rather than one number, so a
# 1 cm poke at the spinous processes does not hide a 4 cm one at the scapula.
#
# Run: Blender --background --python tools/blender/fitcheck.py -- <skeleton.glb> <skin.glb>
import bpy
import sys
import os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
INNER = argv[0] if argv else "assets/organs/skeleton.glb"
OUTER = argv[1] if len(argv) > 1 else "assets/organs/skin.glb"


INNER_PREFIX = "INNER_"


def load(path, prefix=""):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    fresh = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    for o in fresh:
        o.name = prefix + o.name
    return fresh


def world_verts(objs):
    # Blender Z-up here; convert to the reference frame: x = left, y = superior, z = anterior.
    return [(100 * (o.matrix_world @ v.co).x,
             100 * (o.matrix_world @ v.co).z,
             -100 * (o.matrix_world @ v.co).y)
            for o in objs for v in o.data.vertices]


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    inner = world_verts(load(INNER, INNER_PREFIX))
    outer = world_verts(load(OUTER))

    # Bucket the envelope's vertices into 1 cm bands of y and keep the extreme x and z of each.
    # This is a LOOSE bound — it tests a point against the band's bounding box, not against the
    # actual cross-section — so it under-reports. It runs first because it names the region;
    # closest_point_on_mesh below is the test that decides.
    bands = {}
    for (x, y, z) in outer:
        k = int(round(y))
        b = bands.setdefault(k, [0.0, 1e9, -1e9])
        b[0] = max(b[0], abs(x))
        b[1] = min(b[1], z)
        b[2] = max(b[2], z)

    # Only the torso stations are a containment claim. Above y +8 the shell is closing into the
    # neck dome and the cervical spine legitimately carries on into a skull that is not modelled
    # here; below y -50 it is closing into the crotch and the pelvis carries on into legs.
    # Measuring those caps just reports the shell's own truncation as a breach.
    Y_HI, Y_LO = 8.0, -50.0
    outside = 0
    worst = {"lateral": (0.0, None), "posterior": (0.0, None), "anterior": (0.0, None)}
    for (x, y, z) in inner:
        k = int(round(y))
        if y > Y_HI or y < Y_LO:
            outside += 1
            continue
        if k not in bands:
            continue                    # outside the envelope's y range (arms, below the crotch)
        half, zb, zf = bands[k]
        for name, over in (("lateral", abs(x) - half),
                           ("posterior", zb - z),
                           ("anterior", z - zf)):
            if over > worst[name][0]:
                worst[name] = (over, (x, y, z))

    ok = True
    for name, (over, at) in worst.items():
        if over <= 0.05:
            print(f"[fit] {name:9s} clear")
        else:
            ok = False
            print(f"[fit] {name:9s} BREACH {over:.2f} cm at "
                  f"(x {at[0]:.1f}, y {at[1]:.1f}, z {at[2]:.1f})")
    print(f"[fit] {outside} vertices above y {Y_HI:+.0f} or below y {Y_LO:+.0f} "
          f"(neck and pelvis continue past the torso shell) — not measured")

    exact = exact_breaches(Y_HI, Y_LO)
    print("[fit] contained" if (ok and not exact) else "[fit] NOT contained")


def exact_breaches(y_hi, y_lo, report=6):
    """The real containment test: for each inner vertex, find the closest point on the shell and
    compare against the surface normal there. The band test above only bounds each 1 cm slice by
    its extremes, so a point can sit inside the box and still be outside the actual
    cross-section — which is how a clavicle end poked through the shoulder unreported."""
    inner_objs = [o for o in bpy.context.scene.objects
                  if o.type == "MESH" and o.name.startswith(INNER_PREFIX)]
    skin = [o for o in bpy.context.scene.objects
            if o.type == "MESH" and o not in inner_objs]
    if not skin:
        return []
    shell = skin[0]
    worst = []
    for o in inner_objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            y_cm = 100 * w.z
            if y_cm > y_hi or y_cm < y_lo:
                continue
            ok, loc, nor, _ = shell.closest_point_on_mesh(shell.matrix_world.inverted() @ w)
            if not ok:
                continue
            d = (w - (shell.matrix_world @ loc)).dot(nor)
            if d > 0.0005:                       # 0.05 cm of slop for float noise
                worst.append((100 * d, (100 * w.x, 100 * w.z, -100 * w.y)))
    worst.sort(reverse=True)
    if not worst:
        print("[fit] exact test: every measured vertex is inside the shell")
    else:
        print(f"[fit] exact test: {len(worst)} vertices OUTSIDE the shell, worst first")
        for d, p in worst[:report]:
            print(f"[fit]   {d:5.2f} cm out at (x {p[0]:6.1f}, y {p[1]:6.1f}, z {p[2]:6.1f})")
        # Group by 5 cm band of y so the output names a REGION to fix rather than one vertex.
        bands = {}
        for d, p in worst:
            k = int(p[1] // 5) * 5
            cur = bands.setdefault(k, [0, 0.0])
            cur[0] += 1
            cur[1] = max(cur[1], d)
        print("[fit] by region (y band: count, worst):")
        for k in sorted(bands, reverse=True):
            n, d = bands[k]
            print(f"[fit]   y {k:+4d}..{k + 5:+4d}: {n:4d} vertices, worst {d:.2f} cm")
    return worst


main()
