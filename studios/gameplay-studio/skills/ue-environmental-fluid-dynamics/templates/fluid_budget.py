#!/usr/bin/env python3
"""Quick memory/compute budget estimator for fluid solver choices (stdlib only)."""
from __future__ import annotations
import argparse, json, math, sys


def particle_budget(volume_m3: float, spacing_m: float, particles_per_m3: float | None = None) -> dict:
    if spacing_m <= 0:
        raise ValueError("spacing_m > 0")
    count = volume_m3 / (spacing_m ** 3) if particles_per_m3 is None else volume_m3 * particles_per_m3
    # Rough per-particle working memory: pos/vel/pressure/density/neighbors etc ~ 96 bytes.
    bytes_per_particle = 96
    return {"particle_count": int(round(count)), "vram_mb_est": round(count * bytes_per_particle / (1024 ** 2), 2)}


def grid_budget(nx: int, ny: int, nz: int = 1, fields_per_cell: int = 8, bytes_per_float: int = 4) -> dict:
    cells = nx * ny * nz
    return {"cells": cells, "vram_mb_est": round(cells * fields_per_cell * bytes_per_float / (1024 ** 2), 2),
            "resolution": [nx, ny, nz]}


def classify(particles: int | None, cells: int | None) -> str:
    p = particles or 0
    c = cells or 0
    if p > 200000 or c > 4000000:
        return "OFFLINE_OR_PRECOMPUTE_ONLY (far above real-time laptop budget)"
    if p > 50000 or c > 1000000:
        return "HERO_ONLY (likely below interactive rates on RTX 2050; measure)"
    if p > 5000 or c > 200000:
        return "INTERACTIVE_CANDIDATE (validate on target hardware)"
    return "LAPTOP_FRIENDLY_CANDIDATE (still measure)"


def self_test() -> None:
    p = particle_budget(8.0, 0.08)
    assert 14000 < p["particle_count"] < 17000, p
    p2 = particle_budget(8.0, 0.04)
    assert abs(p2["particle_count"] / p["particle_count"] - 8.0) < 0.02, "halving spacing cubes count"
    g = grid_budget(64, 64, 64)
    assert g["cells"] == 262144 and 0 < g["vram_mb_est"] < 100
    assert "HERO" in classify(None, 128 ** 3) or "HERO" in classify(None, 64 ** 3)
    assert "OFFLINE" in classify(500000, None)
    assert "LAPTOP" in classify(1000, None)
    s = grid_budget(256, 256, 1)
    assert s["cells"] == 65536
    # memory formula deterministic
    assert json.dumps(particle_budget(2.0, 0.1), sort_keys=True) == json.dumps(particle_budget(2.0, 0.1), sort_keys=True)
    print("fluid_budget self-test OK", json.dumps({"p50k": p, "p100k": p2, "g64": g}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--volume", type=float)
    ap.add_argument("--spacing", type=float)
    ap.add_argument("--grid", nargs=3, type=int, metavar=("NX", "NY", "NZ"))
    args = ap.parse_args()
    if args.self_test or (args.volume is None and args.grid is None):
        self_test()
        return 0
    out = {}
    if args.volume and args.spacing:
        p = particle_budget(args.volume, args.spacing); out["particles"] = {**p, "class": classify(p["particle_count"], None)}
    if args.grid:
        g = grid_budget(*args.grid); out["grid"] = {**g, "class": classify(None, g["cells"])}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
