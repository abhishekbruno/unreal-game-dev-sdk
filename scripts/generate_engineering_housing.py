"""Generate a dimensioned bevelled housing OBJ in millimetres."""
import argparse
import collections
import itertools
import json
import math
from pathlib import Path


def generate(output, dimensions, bevel):
    half = tuple(n / 2 for n in dimensions)
    if not all(2 <= n <= 100_000 for n in dimensions) or not 0 < bevel < min(half):
        raise ValueError("dimensions and bevel must define a nonempty solid")
    signs = list(itertools.product((-1, 1), repeat=3))
    points = sorted({
        tuple(sign[i] * (half[i] - (0 if i == outer else bevel)) for i in range(3))
        for sign in signs for outer in range(3)
    })
    lines = ["# Millimetres. Apply the corresponding scene-unit scale.", "mtllib housing.mtl"]
    lines.extend(f"v {x:g} {y:g} {z:g}" for x, y, z in points)
    edges = collections.Counter()
    triangles = 0
    offset = 1
    for count in range(1, 4):
        for axes in itertools.combinations(range(3), count):
            for signs in itertools.product((-1, 1), repeat=count):
                limit = sum(half[axis] for axis in axes) - (count - 1) * bevel
                ids = [i for i, p in enumerate(points) if abs(sum(
                    sign * p[axis] for axis, sign in zip(axes, signs, strict=True)) - limit) < 1e-7]
                a, b = (axes[0] + 1) % 3, (axes[0] + 2) % 3
                center_a = sum(points[i][a] for i in ids) / len(ids)
                center_b = sum(points[i][b] for i in ids) / len(ids)
                ids.sort(key=lambda i: math.atan2(signs[0] * (points[i][b] - center_b),
                                                   points[i][a] - center_a))
                edges.update(tuple(sorted(pair)) for pair in zip(ids, ids[1:] + ids[:1]))
                for i in ids:
                    u, v = points[i][a] / dimensions[a] + .5, points[i][b] / dimensions[b] + .5
                    lines.append(f"vt {u:.8f} {v:.8f}")
                lines.append("usemtl panel" if count == 1 else "usemtl bevel")
                for i in range(1, len(ids) - 1):
                    lines.append("f " + " ".join(f"{ids[k] + 1}/{offset + k}" for k in (0, i, i + 1)))
                    triangles += 1
                offset += len(ids)
    if not all(n == 2 for n in edges.values()):
        raise ValueError("housing surface is not watertight")
    output.mkdir(parents=True, exist_ok=False)
    (output / "housing.obj").write_text("\n".join(lines) + "\n", encoding="utf8")
    (output / "housing.mtl").write_text("newmtl panel\nKd 0.18 0.21 0.25\n"
                                       "newmtl bevel\nKd 0.12 0.14 0.17\n", encoding="utf8")
    result = dict(dimensions_mm=dimensions, bevel_mm=bevel, vertices=len(points), triangles=triangles,
                  detail="L1", collision_box_dimensions_mm=dimensions)
    (output / "housing.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dimensions", nargs=3, type=int, default=[320, 220, 120])
    parser.add_argument("--bevel", type=int, default=8)
    args = parser.parse_args()
    print(json.dumps(generate(args.output, args.dimensions, args.bevel)))
