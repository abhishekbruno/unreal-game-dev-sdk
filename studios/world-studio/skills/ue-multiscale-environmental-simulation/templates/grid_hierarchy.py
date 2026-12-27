#!/usr/bin/env python3
"""Nested grid hierarchy, conservative aggregate/distribute and round-trip checks.

Stdlib only. Demonstrates cell ID mapping, extensive/intensive aggregation and
conservation. Run --self-test.
"""
from __future__ import annotations
import argparse, hashlib, json, sys

FACTOR = 4


def cell_id(level: int, ix: int, iy: int) -> str:
    return f"{level}:{ix}:{iy}"


def parent_of(level: int, ix: int, iy: int, factor: int = FACTOR) -> tuple[int, int, int]:
    return level + 1, ix // factor, iy // factor


def children_of(level: int, ix: int, iy: int, factor: int = FACTOR) -> list[tuple[int, int, int]]:
    out = []
    for dy in range(factor):
        for dx in range(factor):
            out.append((level - 1, ix * factor + dx, iy * factor + dy))
    return out


def aggregate_extensive(children_values: list[float], weights: list[float] | None = None) -> float:
    """Total mass/volume/energy: plain sum across children."""
    return sum(children_values)


def distribute_extensive(parent_total: float, weights: list[float]) -> list[float]:
    """Distribute a total across children proportionally to weights, preserving exact sum."""
    s = sum(weights)
    if s <= 0:
        raise ValueError("weights must sum > 0")
    vals = [parent_total * w / s for w in weights]
    # Correct floating residual on the largest-weight child.
    k = max(range(len(vals)), key=lambda i: weights[i])
    vals[k] += parent_total - sum(vals)
    return vals


def aggregate_intensive(values: list[float], areas: list[float]) -> float:
    """Area-weighted average for intensive quantities (temperature, concentration)."""
    a = sum(areas)
    if a <= 0:
        raise ValueError("areas must sum > 0")
    return sum(v * ar for v, ar in zip(values, areas)) / a


def distribute_intensive(parent_value: float, n_children: int) -> list[float]:
    return [parent_value] * n_children


def bilinear(field: list[list[float]], u: float, v: float) -> float:
    """Sample field[row][col] at normalized (u=x, v=y) in [0,1]; clamp edges."""
    h = len(field)
    w = len(field[0])
    u = min(1.0, max(0.0, u)) * (w - 1)
    v = min(1.0, max(0.0, v)) * (h - 1)
    x0, y0 = int(u // 1), int(v // 1)
    x1, y1 = min(w - 1, x0 + 1), min(h - 1, y0 + 1)
    fx, fy = u - x0, v - y0
    a = field[y0][x0] * (1 - fx) + field[y0][x1] * fx
    b = field[y1][x0] * (1 - fx) + field[y1][x1] * fx
    return a * (1 - fy) + b * fy


def roundtrip_check(n_parent_x: int = 4, n_parent_y: int = 3, factor: int = FACTOR) -> dict:
    parent = {(1, x, y): 100.0 + x * 13.7 + y * 7.3 for x in range(n_parent_x) for y in range(n_parent_y)}
    child_mass: dict[tuple[int, int, int], float] = {}
    for (lvl, px, py), total in parent.items():
        # deterministic uneven weights (terrain capacity etc.)
        weights = [1.0 + 0.1 * ((dx * 5 + dy * 3 + px + py) % 7) for dy in range(factor) for dx in range(factor)]
        vals = distribute_extensive(total, weights)
        for (clvl, cx, cy), v in zip(children_of(lvl, px, py, factor), vals):
            child_mass[(clvl, cx, cy)] = child_mass.get((clvl, cx, cy), 0.0) + v
    agg: dict[tuple[int, int, int], float] = {}
    for (clvl, cx, cy), v in child_mass.items():
        p = parent_of(clvl, cx, cy, factor)
        agg.setdefault(p, []).append(v)
    agg_totals = {k: aggregate_extensive(v) for k, v in agg.items()}
    max_err = max(abs(agg_totals[k] - parent[k]) for k in parent)
    total_parent = sum(parent.values())
    total_child = sum(child_mass.values())
    # Bijective mapping: every cell has exactly one parent and expected child count
    counts = {k: len(v) for k, v in agg.items()}
    assert all(c == factor * factor for c in counts.values())
    assert set(agg_totals) == set(parent)
    return {"total_parent": round(total_parent, 6), "total_child": round(total_child, 6),
            "max_roundtrip_error": max_err, "parents": len(parent), "children": len(child_mass)}


def self_test() -> None:
    res = roundtrip_check()
    assert res["max_roundtrip_error"] < 1e-9, res
    # intensive aggregation
    avg = aggregate_intensive([10.0, 20.0, 30.0], [1.0, 2.0, 1.0])
    assert abs(avg - 20.0) < 1e-9
    # bilinear interpolation corners/centre
    f = [[0.0, 10.0], [20.0, 30.0]]
    assert bilinear(f, 0, 0) == 0.0 and bilinear(f, 1, 1) == 30.0
    assert abs(bilinear(f, 0.5, 0.5) - 15.0) < 1e-9
    # cell id/parent/children symmetry
    p = parent_of(2, 37, 29)
    assert (2, 37, 29) in children_of(*p)
    # determinism
    r1 = json.dumps(res, sort_keys=True)
    r2 = json.dumps(roundtrip_check(), sort_keys=True)
    assert r1 == r2
    print("grid_hierarchy self-test OK", hashlib.sha256(r1.encode()).hexdigest()[:16], res["total_parent"], res["children"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
