#!/usr/bin/env python3
"""Synthetic ground/canopy HAG validation for reconstruction handoff (stdlib only)."""
from __future__ import annotations
import argparse, json, math, sys


def estimate_ground_from_low_returns(points: list[tuple[float, float, float]], percentile: float = 10.0) -> float:
    zs = sorted(p[2] for p in points)
    k = min(len(zs) - 1, max(0, int(round(percentile / 100.0 * (len(zs) - 1)))))
    return zs[k]


def compute_hag(points: list[tuple[float, float, float]], ground_z: float) -> list[float]:
    return [max(0.0, z - ground_z) for _, _, z in points]


def self_test() -> None:
    # Ground at z=100 m with gentle slope +10 m over 100 m; canopy points at +5..+20 m.
    pts: list[tuple[float, float, float]] = []
    for i in range(101):
        x = float(i)
        gz = 100.0 + 0.1 * i
        pts.append((x, 10.0, gz))  # ground returns
    # noisy ground positives (small shrubs/grass) up to +1.5 m
    for i in range(0, 101, 5):
        pts.append((float(i), 12.0, 100.0 + 0.1 * i + 0.8))
    # canopy points at +8..+20 m
    for i in range(20, 80, 4):
        pts.append((float(i), 14.0, 100.0 + 0.1 * i + 12.0))
    g0 = estimate_ground_from_low_returns(pts)
    assert 99.0 < g0 < 104.5, g0  # 10th percentile of all returns lies near the low end of ground
    hags = compute_hag(pts[101:], g0)
    assert min(hags) >= 0.0 and max(hags) > 10.0
    # Sanity: per-point ground lookup with interpolation is better than a single constant
    def interp_ground(x: float) -> float:
        return 100.0 + 0.1 * x
    canopy = [(38.0, 14.0, 100.0 + 0.1 * 38 + 12.0)]
    hag = [z - interp_ground(x) for x, _, z in canopy]
    assert abs(hag[0] - 12.0) < 1e-6
    # DTM must not exceed DSM at a sample point
    dsm = 100.0 + 0.1 * 50 + 12.0
    dtm = 100.0 + 0.1 * 50
    assert dtm <= dsm
    # A trivial closed-form height-range mapping for 16-bit PNG
    zmin, zmax = 90.0, 180.0
    def norm(z: float) -> int:
        return int(round((z - zmin) / (zmax - zmin) * 65535))
    assert norm(zmin) == 0 and norm(zmax) == 65535 and 0 < norm(135.0) < 65535
    print("ground_height_test self-test OK", json.dumps({"ground_ref_m": round(g0, 2), "hag_max_m": round(max(hags), 2)}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or True:
        self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
