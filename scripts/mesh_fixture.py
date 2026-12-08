"""Generate an original, self-contained one-meter cube GLB fixture."""

import argparse
import json
import struct
from pathlib import Path


def build_glb():
    # Each face has its own vertices so the normals remain flat at edges.
    axes = ((0, 1, 2), (1, 2, 0), (2, 0, 1))
    vertices, normals, uvs, indices = [], [], [], []
    corners = ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
    for axis, horizontal, vertical in axes:
        for sign in (-1, 1):
            first = len(vertices)
            for u, v in corners:
                vertex = [0.0, 0.0, 0.0]
                vertex[axis], vertex[horizontal], vertex[vertical] = 0.5 * sign, u * sign, v
                vertices.append(vertex)
                normal = [0.0, 0.0, 0.0]
                normal[axis] = float(sign)
                normals.append(normal)
                uvs.append((u + 0.5, v + 0.5))
            indices.extend(first + i for i in (0, 1, 2, 0, 2, 3))

    def floats(rows):
        return b"".join(struct.pack("<" + "f" * len(row), *row) for row in rows)

    streams = [floats(vertices), floats(normals), floats(uvs),
               struct.pack("<" + "H" * len(indices), *indices)]
    data = b""
    views = []
    for i, payload in enumerate(streams):
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(payload),
                      "target": 34963 if i == 3 else 34962})
        data += payload
    accessors = [
        {"bufferView": 0, "componentType": 5126, "count": len(vertices), "type": "VEC3",
         "min": [-0.5] * 3, "max": [0.5] * 3},
        {"bufferView": 1, "componentType": 5126, "count": len(normals), "type": "VEC3"},
        {"bufferView": 2, "componentType": 5126, "count": len(uvs), "type": "VEC2"},
        {"bufferView": 3, "componentType": 5123, "count": len(indices), "type": "SCALAR"},
    ]
    doc = {
        "asset": {"version": "2.0", "generator": "Unreal Game Development SDK"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"name": "SDKOriginalCube", "primitives": [
            {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
             "indices": 3, "material": 0},
        ]}],
        "materials": [{"name": "SDKFixtureSurface", "pbrMetallicRoughness": {
            "baseColorFactor": [0.12, 0.5, 0.8, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.7,
        }}],
        "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}],
    }
    encoded = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    encoded += b" " * (-len(encoded) % 4)
    chunks = struct.pack("<I4s", len(encoded), b"JSON") + encoded
    chunks += struct.pack("<I4s", len(data), b"BIN\x00") + data
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    if path.suffix.lower() != ".glb":
        parser.error("Output must use the .glb extension")
    with path.open("xb") as out:
        out.write(build_glb())
    print(path)


if __name__ == "__main__":
    main()
