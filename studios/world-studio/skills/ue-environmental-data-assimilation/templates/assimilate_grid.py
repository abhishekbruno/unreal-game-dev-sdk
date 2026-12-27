#!/usr/bin/env python3
"""Offline grid normalization/assimilation helpers (stdlib only).

Includes unit conversions, bilinear sampling, time interpolation and 1D/2D
conservative area remap for axis-aligned grids, with self-tests.
Usage: python assimilate_grid.py --self-test
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys


def k_to_c(k: float) -> float:
    return k - 273.15


def wind_from_to_speed_dir(u: float, v: float) -> tuple[float, float]:
    """u,v (east,north, m/s) -> (speed, direction_to_deg clockwise from north)."""
    speed = math.hypot(u, v)
    direction_to = (math.degrees(math.atan2(u, v)) + 360.0) % 360.0
    return speed, direction_to


def wind_dir_speed_to_uv(direction_from_deg: float, speed: float) -> tuple[float, float]:
    """Meteorological 'from' direction -> vector u (east), v (north) toward."""
    rad = math.radians(direction_from_deg)
    return -speed * math.sin(rad), -speed * math.cos(rad)


def precip_accum_to_rate_mm_h(accum_mm: float, interval_h: float) -> float:
    if interval_h <= 0:
        raise ValueError("interval_h must be > 0")
    return accum_mm / interval_h


def radiation_accum_to_wm2(accum_j_m2: float, interval_s: float) -> float:
    if interval_s <= 0:
        raise ValueError("interval_s must be > 0")
    return accum_j_m2 / interval_s


def bilinear(field: list[list[float]], valid: list[list[bool]] | None, u: float, v: float) -> float:
    """Bilinear sample of field[row][col] at normalized (u=x, v=y) in [0,1].
    Masked invalid neighbours are excluded and weights renormalized."""
    h, w = len(field), len(field[0])
    u = min(1.0, max(0.0, u)) * (w - 1)
    v = min(1.0, max(0.0, v)) * (h - 1)
    x0, y0 = int(u // 1), int(v // 1)
    x1, y1 = min(w - 1, x0 + 1), min(h - 1, y0 + 1)
    fx, fy = u - x0, v - y0
    corners = [(x0, y0, (1 - fx) * (1 - fy)), (x1, y0, fx * (1 - fy)),
               (x0, y1, (1 - fx) * fy), (x1, y1, fx * fy)]
    num = 0.0; den = 0.0
    for x, y, wgt in corners:
        if valid is not None and not valid[y][x]:
            continue
        num += field[y][x] * wgt
        den += wgt
    if den <= 0:
        raise ValueError("no valid neighbours")
    return num / den


def remap_axis_conservative(values: list[float], src_edges: list[float], dst_edges: list[float]) -> list[float]:
    """Conservative 1D remap preserving integral sum(value*width) over overlapping extents.
    Assumes shared domain bounds src_edges[0]==dst_edges[0] and last==last."""
    if abs(src_edges[0] - dst_edges[0]) > 1e-9 or abs(src_edges[-1] - dst_edges[-1]) > 1e-9:
        raise ValueError("shared bounds required for conservative remap")
    out = []
    for j in range(len(dst_edges) - 1):
        a, b = dst_edges[j], dst_edges[j + 1]
        total = 0.0
        for i in range(len(values)):
            lo = max(a, src_edges[i]); hi = min(b, src_edges[i + 1])
            if hi > lo:
                total += values[i] * (hi - lo)
        out.append(total / (b - a))
    return out


def remap_area_conservative_2d(values: list[list[float]], src_edges: list[float], dst_edges: list[float]) -> list[list[float]]:
    """Separable conservative 2D remap on square axis edges (x and y share grid axes)."""
    tmp = [remap_axis_conservative(row, src_edges, dst_edges) for row in values]
    cols = [[tmp[y][x] for y in range(len(tmp))] for x in range(len(tmp[0]))]
    cols2 = [remap_axis_conservative(col, src_edges, dst_edges) for col in cols]
    ny = len(dst_edges) - 1; nx = ny
    return [[cols2[x][y] for x in range(nx)] for y in range(ny)]


def time_interpolate(t: float, t0: float, t1: float, v0: float, v1: float, hold: bool = False) -> float:
    if t1 <= t0:
        return v1
    if hold:
        return v0 if t < t1 else v1
    f = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
    return v0 + (v1 - v0) * f


def integrate_rate(rate_fn, t0: float, t1: float, steps: int = 10) -> float:
    """Simple trapezoid integration of a rate (mm/h) over hours -> mm."""
    dt = (t1 - t0) / steps
    total = 0.0
    for i in range(steps):
        a = t0 + i * dt; b = a + dt
        total += 0.5 * (rate_fn(a) + rate_fn(b)) * dt
    return total


def self_test() -> None:
    assert abs(k_to_c(273.15)) < 1e-9 and abs(k_to_c(300.0) - 26.85) < 1e-9
    u, v = wind_dir_speed_to_uv(270.0, 10.0)  # wind from west -> blows east
    assert abs(u - 10.0) < 1e-9 and abs(v) < 1e-9
    speed, dto = wind_from_to_speed_dir(u, v)
    assert abs(speed - 10.0) < 1e-9 and abs(dto - 90.0) < 1e-9
    assert abs(precip_accum_to_rate_mm_h(12.0, 6.0) - 2.0) < 1e-9
    assert abs(radiation_accum_to_wm2(360000.0, 3600.0) - 100.0) < 1e-9
    # Bilinear + mask
    f = [[0.0, 10.0], [20.0, 30.0]]
    assert abs(bilinear(f, None, 0.5, 0.5) - 15.0) < 1e-9
    # Masked corner excluded and remaining weights renormalized: (0*.25 + 20*.25 + 30*.25) / .75
    assert abs(bilinear(f, [[True, False], [True, True]], 0.5, 0.5) - 50.0 / 3.0) < 1e-9
    # Conservative 1D remap preserves integral: src 4 equal cells values [1,2,3,4] -> dst 2 equal cells
    src_edges = [0, 1, 2, 3, 4]
    dst_edges = [0, 2, 4]
    out = remap_axis_conservative([1.0, 2.0, 3.0, 4.0], src_edges, dst_edges)
    assert out == [1.5, 3.5], out
    assert abs(sum(v * (src_edges[i + 1] - src_edges[i]) for i, v in enumerate([1, 2, 3, 4])) -
               sum(out[i] * (dst_edges[i + 1] - dst_edges[i]) for i in range(2))) < 1e-12
    # Non-aligned edges
    out2 = remap_axis_conservative([1.0, 1.0, 1.0, 1.0], [0, 1, 2, 3, 4], [0, 1.5, 4])
    assert abs(out2[0] - 1.0) < 1e-12 and abs(out2[1] - 1.0) < 1e-12
    # 2D conservative remap preserves total mass
    vals = [[1.0, 2.0, 3.0, 4.0], [2.0, 4.0, 6.0, 8.0], [3.0, 6.0, 9.0, 12.0], [4.0, 8.0, 12.0, 16.0]]
    out2d = remap_area_conservative_2d(vals, [0, 1, 2, 3, 4], [0, 2, 4])
    mass_src = sum(sum(r) for r in vals)
    mass_dst = sum(out2d[y][x] * 2 * 2 for y in range(2) for x in range(2))
    assert abs(mass_src - mass_dst) < 1e-9, (mass_src, mass_dst, out2d)
    # Time interpolation and flux integration
    assert abs(time_interpolate(0.5, 0, 1, 0, 10) - 5.0) < 1e-9
    assert time_interpolate(0.9, 0, 1, 0, 10, hold=True) == 0.0
    assert abs(integrate_rate(lambda t: 2.0, 0, 6) - 12.0) < 1e-9
    print("assimilate_grid self-test OK", hashlib.sha256(json.dumps(out2d).encode()).hexdigest()[:16])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
