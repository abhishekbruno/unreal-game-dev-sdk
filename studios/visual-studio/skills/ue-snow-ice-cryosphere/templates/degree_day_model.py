#!/usr/bin/env python3
"""Simple deterministic snow accumulation / degree-day melt model with mass ledger.

Units: temperature C, precipitation mm water/h, snow depth in metres (density kg/m3).
Stdlib only. Run --self-test for verification.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys


def step(state: dict, temp_c: float, precip_mm_h: float, wind_m_s: float, dt_h: float,
         ddf_mm_per_c_day: float = 3.5, rain_melt_factor: float = 0.002,
         snow_temp_high: float = 2.0, snow_temp_low: float = -1.0, max_depth_m: float = 1.5) -> dict:
    if dt_h <= 0:
        raise ValueError("dt_h must be > 0")
    # Phase partitioning with linear transition band and hysteresis state.
    if state.get("phase", "snow") == "snow":
        snow_frac = 1.0 if temp_c <= snow_temp_low else max(0.0, (snow_temp_high - temp_c) / (snow_temp_high - snow_temp_low))
    else:
        snow_frac = 0.0 if temp_c >= snow_temp_high else min(1.0, (snow_temp_high - temp_c) / (snow_temp_high - snow_temp_low)) * 0.5
    state["phase"] = "snow" if snow_frac >= 0.5 else "rain"
    precip_snow_mm = precip_mm_h * snow_frac * dt_h
    rain_mm = precip_mm_h * (1.0 - snow_frac) * dt_h
    # Fresh snow density ~ 100 kg/m3 with wind compaction up to ~180.
    fresh_density = min(220.0, 90.0 + 6.0 * max(0.0, wind_m_s))
    new_depth = precip_snow_mm / 1000.0 * (1000.0 / fresh_density)
    depth = state["depth_m"] + new_depth
    swe = state["swe_mm"] + precip_snow_mm
    # Warm spells age/compact snow (simple settling).
    age_h = state.get("age_h", 0.0) + dt_h
    if depth > 0 and temp_c > 0:
        density = min(500.0, 1000.0 * swe / max(1e-6, depth * 1000.0))
        density = max(fresh_density, density) * (1.0 + 0.02 * dt_h * min(2.0, temp_c))
        depth = max(0.0, swe / 1000.0 * (1000.0 / density))
    # Melt: degree-day + rain-on-snow contribution.
    melt_mm = 0.0
    if temp_c > 0 and swe > 0:
        melt_mm = ddf_mm_per_c_day * temp_c * (dt_h / 24.0)
        melt_mm += rain_melt_factor * rain_mm * max(0.0, temp_c)
        melt_mm = min(melt_mm, swe)
        swe -= melt_mm
    depth_mm_equiv = swe  # mm water equivalent
    density = (1000.0 * swe / (depth * 1000.0)) if depth > 1e-9 else 0.0
    if depth > max_depth_m and swe > 0:
        overflow = (depth - max_depth_m)
        depth = max_depth_m
        # Overflow compacts/slides; keep SWE consistent with clamped depth/density cap.
        swe = min(swe, depth * 1000.0 * 500.0 / 1000.0)
    state.update({
        "depth_m": round(depth, 6),
        "swe_mm": round(swe, 6),
        "density_kg_m3": round(density, 2),
        "age_h": round(age_h, 3),
        "melt_mm_total": round(state.get("melt_mm_total", 0.0) + melt_mm, 6),
        "rain_mm_total": round(state.get("rain_mm_total", 0.0) + rain_mm, 6),
        "last_melt_mm": round(melt_mm, 6),
    })
    return state


def digest(o: dict) -> str:
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def run_cycle(seed_state=None) -> tuple[dict, list[dict]]:
    st = {"depth_m": 0.0, "swe_mm": 0.0, "age_h": 0.0, "melt_mm_total": 0.0,
          "rain_mm_total": 0.0, "phase": "rain"}
    if seed_state:
        st.update(seed_state)
    rows = []
    # 6h steps: 2 days cold snow, 1 day warming/melt, 1 day refreeze.
    weather = [(-6, 2.0, 4.0)] * 8 + [(4, 0.5, 2.0)] * 4 + [(-2, 0.0, 1.0)] * 4
    for t, (temp, precip, wind) in enumerate(weather):
        st = step(st, temp, precip, wind, dt_h=6.0)
        st["step"] = t
        rows.append(dict(st))
    return st, rows


def self_test() -> None:
    st, rows = run_cycle()
    first = rows[0]
    assert first["depth_m"] > 0, "snow accumulates when cold"
    assert first["swe_mm"] > 0
    total_in = sum(float(r["precip_mm_h"]) for r in [])  # placeholder for clarity
    # Mass ledger: total input snow as SWE = current SWE + total melt
    st2, rows2 = run_cycle()
    assert digest(st) == digest(st2), "deterministic"
    assert st["melt_mm_total"] > 0, "warm period melts snow"
    assert st["swe_mm"] >= 0 and st["depth_m"] >= 0
    # Closed ledger check using input events.
    total_input_swe = 0.0
    st3 = {"depth_m": 0.0, "swe_mm": 0.0, "age_h": 0.0, "melt_mm_total": 0.0,
           "rain_mm_total": 0.0, "phase": "rain"}
    ev = [(-6, 2.0, 4.0)] * 8 + [(4, 0.5, 2.0)] * 4 + [(-2, 0.0, 1.0)] * 4
    for temp, precip, wind in ev:
        prev_phase = st3["phase"]
        st3 = step(st3, temp, precip, wind, dt_h=6.0)
        # compute snow input for ledger
        if prev_phase == "snow":
            sf = 1.0 if temp <= -1.0 else max(0.0, (2.0 - temp) / 3.0)
        else:
            sf = 0.0 if temp >= 2.0 else min(1.0, (2.0 - temp) / 3.0) * 0.5
        total_input_swe += precip * sf * 6.0
    # clamp loss only if overflow occurred (not in this scenario)
    assert abs((st3["swe_mm"] + st3["melt_mm_total"]) - total_input_swe) < 0.02, "SWE ledger"
    # wet bulb/phase table examples
    s = {"depth_m": 0.0, "swe_mm": 0.0, "age_h": 0.0, "melt_mm_total": 0.0, "rain_mm_total": 0.0, "phase": "rain"}
    s = step(s, 1.5, 10.0, 5.0, 1.0)
    assert s["depth_m"] > 0, "mixed phase near threshold yields some snow"
    s2 = {"depth_m": 0.0, "swe_mm": 0.0, "age_h": 0.0, "melt_mm_total": 0.0, "rain_mm_total": 0.0, "phase": "snow"}
    s2 = step(s2, 5.0, 0.0, 0.0, 1.0)
    assert s2["phase"] == "rain", "warm temp flips to rain"
    print("degree_day_model self-test OK", digest(st)[:16])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    st, rows = run_cycle()
    print(json.dumps({"final": st, "rows": len(rows), "sha256": digest(st)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
