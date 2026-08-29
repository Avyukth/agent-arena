#!/usr/bin/env python3
"""glbinfo.py — read the glTF JSON chunk straight out of a .glb and report what actually shipped.

The colour zones ride on a COLOR_0 vertex attribute. Whether that attribute survived the
exporter, the Draco pass and the material collapse is not visible in a render (a viewer that
ignores COLOR_0 just shows the white base colour) and not visible in the build log. So read it
out of the file. Also reports primitive count, because primitives are draw calls and the body
has a budget of 14 (BUILD-NOTES 12.5).

Run: python3 tools/blender/glbinfo.py assets/organs/*.glb
"""
import json
import struct
import sys


def read_gltf_json(path):
    with open(path, "rb") as f:
        magic, _version, _length = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            raise ValueError(f"{path}: not a glb")
        while True:
            header = f.read(8)
            if len(header) < 8:
                raise ValueError(f"{path}: no JSON chunk")
            clen, ctype = struct.unpack("<II", header)
            data = f.read(clen)
            if ctype == 0x4E4F534A:
                return json.loads(data)


def main(paths):
    for path in paths:
        g = read_gltf_json(path)
        prims = [p for m in g.get("meshes", []) for p in m.get("primitives", [])]
        attrs = sorted({a for p in prims for a in p.get("attributes", {})})
        draco = any("KHR_draco_mesh_compression" in p.get("extensions", {}) for p in prims)
        tris = 0
        for p in prims:
            ext = p.get("extensions", {}).get("KHR_draco_mesh_compression")
            idx = ext["attributes"] and p.get("indices") if ext else p.get("indices")
            if p.get("indices") is not None:
                tris += g["accessors"][p["indices"]]["count"] // 3
        mats = []
        for m in g.get("materials", []):
            pbr = m.get("pbrMetallicRoughness", {})
            base = pbr.get("baseColorFactor", [1, 1, 1, 1])
            mats.append(f"{m.get('name', '?')} base=({base[0]:.2f},{base[1]:.2f},{base[2]:.2f}) "
                        f"rough={pbr.get('roughnessFactor', 1.0):.2f} "
                        f"metal={pbr.get('metallicFactor', 1.0):.2f}")
        name = path.rsplit("/", 1)[-1]
        colour = "COLOR_0 PRESENT" if "COLOR_0" in attrs else "*** COLOR_0 MISSING ***"
        print(f"{name}: {len(prims)} primitive(s) = {len(prims)} draw call(s), "
              f"{tris} triangles, draco={'yes' if draco else 'no'}")
        print(f"  attributes: {', '.join(attrs)}   -> {colour}")
        for m in mats:
            print(f"  material: {m}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["assets/organs/skeleton.glb"])
