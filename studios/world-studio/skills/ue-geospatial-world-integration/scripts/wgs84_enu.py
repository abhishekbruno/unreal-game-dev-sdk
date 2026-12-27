#!/usr/bin/env python3
"""WGS84 geodetic <-> ECEF <-> local ENU conversion + haversine (stdlib only).

Usage:
  python wgs84_enu.py --self-test
  python wgs84_enu.py --origin LAT LON H --point LAT LON H
"""
from __future__ import annotations
import argparse, json, math, sys

A = 6378137.0
F_WGS84 = 1.0 / 298.257223563
E2 = 2 * F_WGS84 - F_WGS84 * F_WGS84


def geodetic_to_ecef(lat_deg: float, lon_deg: float, h: float) -> tuple[float, float, float]:
    lat, lon = math.radians(lat_deg), math.radians(lon_deg)
    sl, cl = math.sin(lat), math.cos(lat)
    n = A / math.sqrt(1 - E2 * sl * sl)
    x = (n + h) * cl * math.cos(lon)
    y = (n + h) * cl * math.sin(lon)
    z = (n * (1 - E2) + h) * sl
    return x, y, z


def ecef_to_geodetic(x: float, y: float, z: float) -> tuple[float, float, float]:
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - E2))
    for _ in range(8):
        sl = math.sin(lat)
        n = A / math.sqrt(1 - E2 * sl * sl)
        h = p / max(1e-12, math.cos(lat)) - n
        lat = math.atan2(z, p * (1 - E2 * n / (n + h)))
    sl = math.sin(lat)
    n = A / math.sqrt(1 - E2 * sl * sl)
    h = p / max(1e-12, math.cos(lat)) - n
    return math.degrees(lat), math.degrees(lon), h


def geodetic_to_enu(lat: float, lon: float, h: float,
                    lat0: float, lon0: float, h0: float) -> tuple[float, float, float]:
    x, y, z = geodetic_to_ecef(lat, lon, h)
    x0, y0, z0 = geodetic_to_ecef(lat0, lon0, h0)
    dx, dy, dz = x - x0, y - y0, z - z0
    la, lo = math.radians(lat0), math.radians(lon0)
    sl, cl, so, co = math.sin(la), math.cos(la), math.sin(lo), math.cos(lo)
    e = -so * dx + co * dy
    n = -sl * co * dx - sl * so * dy + cl * dz
    u = cl * co * dx + cl * so * dy + sl * dz
    return e, n, u


def enu_to_geodetic(e: float, n: float, u: float,
                    lat0: float, lon0: float, h0: float) -> tuple[float, float, float]:
    x0, y0, z0 = geodetic_to_ecef(lat0, lon0, h0)
    la, lo = math.radians(lat0), math.radians(lon0)
    sl, cl, so, co = math.sin(la), math.cos(la), math.sin(lo), math.cos(lo)
    dx = -so * e - sl * co * n + cl * co * u
    dy = co * e - sl * so * n + cl * so * u
    dz = cl * n + sl * u
    return ecef_to_geodetic(x0 + dx, y0 + dy, z0 + dz)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371008.8  # mean Earth radius
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def to_unreal_cm(e: float, n: float, u: float) -> tuple[float, float, float]:
    return e * 100.0, n * 100.0, u * 100.0


def self_test() -> None:
    # Known: origin at (0,0,0) on equator -> ECEF (a,0,0)
    x, y, z = geodetic_to_ecef(0, 0, 0)
    assert abs(x - A) < 1e-6 and abs(y) < 1e-6 and abs(z) < 1e-6
    # North pole -> z = b = a*(1-f)
    x, y, z = geodetic_to_ecef(90, 0, 0)
    b = A * (1 - F_WGS84)
    assert abs(z - b) < 1e-4 and abs(x) < 1e-6
    # Round-trip
    lat, lon, h = 28.6139, 77.2090, 216.0
    x, y, z = geodetic_to_ecef(lat, lon, h)
    la, lo, hh = ecef_to_geodetic(x, y, z)
    assert abs(la - lat) < 1e-9 and abs(lo - lon) < 1e-9 and abs(hh - h) < 1e-5
    # ENU: point ~0.01 deg north of origin -> N ~ 1111 m, E ~ 0, U small positive/negative curvature
    lat0, lon0, h0 = 45.0, 10.0, 100.0
    e, n, u = geodetic_to_enu(lat0 + 0.01, lon0, h0, lat0, lon0, h0)
    assert abs(e) < 1e-3 and 1100 < n < 1120, (e, n, u)
    # East offset ~ 0.01 deg lon at 45N -> E ~ 786 m
    e2, n2, u2 = geodetic_to_enu(lat0, lon0 + 0.01, h0, lat0, lon0, h0)
    assert 780 < e2 < 792 and abs(n2) < 0.1, (e2, n2, u2)  # small convergence term at 45N
    # round-trip ENU -> geodetic
    la2, lo2, h2 = enu_to_geodetic(e2, n2, u2, lat0, lon0, h0)
    assert abs(la2 - lat0) < 1e-9 and abs(lo2 - (lon0 + 0.01)) < 1e-9 and abs(h2 - h0) < 1e-4
    # Haversine 1 deg latitude ~ 111.2 km
    d = haversine_m(0, 0, 1, 0)
    assert 111000 < d < 111500, d
    # 1 m = 100 uu
    assert to_unreal_cm(1.0, 2.0, 3.0) == (100.0, 200.0, 300.0)
    print("wgs84_enu self-test OK", json.dumps({"n_m": round(n, 3), "e_m": round(e2, 3), "d_1deg_m": round(d, 1)}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--origin", nargs=3, type=float, metavar=("LAT", "LON", "H"))
    ap.add_argument("--point", nargs=3, type=float, metavar=("LAT", "LON", "H"))
    args = ap.parse_args()
    if args.self_test or not (args.origin and args.point):
        self_test()
        return 0
    e, n, u = geodetic_to_enu(args.point[0], args.point[1], args.point[2], *args.origin)
    print(json.dumps({"enu_m": [e, n, u], "unreal_cm": to_unreal_cm(e, n, u),
                      "haversine_m": haversine_m(args.origin[0], args.origin[1], args.point[0], args.point[1])}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
