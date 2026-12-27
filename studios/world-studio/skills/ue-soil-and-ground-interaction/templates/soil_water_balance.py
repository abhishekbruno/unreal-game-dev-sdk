#!/usr/bin/env python3
"""Deterministic bucket soil-water balance with infiltration, drainage, ET and ledger.

Stdlib only. Units: water depth in mm per soil layer; theta volumetric (m3/m3).
Usage: python soil_water_balance.py --self-test
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys

SOILS = {
    "sand": {"porosity": 0.40, "field_capacity": 0.14, "wilting_point": 0.05, "infil_mm_h": 120.0, "drain_per_h": 0.35, "mud_mult": 0.6},
    "loam": {"porosity": 0.46, "field_capacity": 0.25, "wilting_point": 0.11, "infil_mm_h": 25.0, "drain_per_h": 0.08, "mud_mult": 1.0},
    "clay": {"porosity": 0.52, "field_capacity": 0.35, "wilting_point": 0.21, "infil_mm_h": 4.0, "drain_per_h": 0.02, "mud_mult": 1.5},
    "peat": {"porosity": 0.80, "field_capacity": 0.55, "wilting_point": 0.15, "infil_mm_h": 12.0, "drain_per_h": 0.015, "mud_mult": 2.4},
    "rock": {"porosity": 0.02, "field_capacity": 0.01, "wilting_point": 0.0, "infil_mm_h": 0.2, "drain_per_h": 0.3, "mud_mult": 0.0},
}


def new_state(soil: str, layer_depth_m: float = 0.5, initial_theta: float | None = None) -> dict:
    sp = SOILS[soil]
    theta = sp["field_capacity"] if initial_theta is None else initial_theta
    theta = max(0.0, min(sp["porosity"], theta))
    water_mm = theta * layer_depth_m * 1000.0
    return {"soil": soil, "layer_depth_m": layer_depth_m, "theta": theta, "water_mm": water_mm,
            "frozen": False, "ledger": {"rain_mm": 0.0, "infiltration_mm": 0.0, "runoff_mm": 0.0,
                                        "drainage_mm": 0.0, "et_mm": 0.0, "overflow_mm": 0.0}}


def step(state: dict, rain_mm_h: float, temp_c: float, pet_mm_day: float, dt_h: float,
         wind_m_s: float = 2.0, rh: float = 0.6, frozen_infiltration_factor: float = 0.02) -> dict:
    sp = SOILS[state["soil"]]
    depth_m = state["layer_depth_m"]
    cap_mm = sp["porosity"] * depth_m * 1000.0
    fc_mm = sp["field_capacity"] * depth_m * 1000.0
    wp_mm = sp["wilting_point"] * depth_m * 1000.0
    rain_mm = max(0.0, rain_mm_h) * dt_h
    # Infiltration capacity decreases with saturation and crusting; frozen soil blocks it.
    sat = state["water_mm"] / max(1e-9, cap_mm)
    infil_cap = sp["infil_mm_h"] * max(0.15, 1.0 - 0.85 * sat) * dt_h
    if temp_c < -0.5:
        state["frozen"] = True
    elif temp_c > 0.5 and state.get("frozen"):
        state["frozen"] = False
    if state.get("frozen"):
        infil_cap *= frozen_infiltration_factor
    infil = min(rain_mm, infil_cap, max(0.0, cap_mm - state["water_mm"]))
    runoff = rain_mm - infil
    water = state["water_mm"] + infil
    # Drainage above field capacity (per hour fraction of excess; cap by available storage headroom).
    excess = max(0.0, water - fc_mm)
    drain = min(excess, excess * sp["drain_per_h"] * dt_h)
    # Slow percolation even in some models; keep simple bucket: below FC no drainage.
    water -= drain
    # ET limited by moisture above wilting point and temp/wind/RH modifiers.
    if temp_c > 0.0 and water > wp_mm:
        temp_mod = max(0.05, min(1.5, temp_c / 20.0))
        wind_mod = 1.0 + 0.15 * min(wind_m_s, 10.0)
        rh_mod = max(0.2, 1.3 - rh)
        pet = max(0.0, pet_mm_day) * (dt_h / 24.0) * temp_mod * wind_mod * rh_mod
        avail_frac = max(0.0, min(1.0, (water - wp_mm) / max(1e-9, fc_mm - wp_mm)))
        et = min(water - wp_mm, pet * avail_frac)
    else:
        et = 0.0
    water -= et
    overflow = max(0.0, water - cap_mm)
    water -= overflow
    state["water_mm"] = round(water, 6)
    state["theta"] = round(water / (depth_m * 1000.0), 6)
    led = state["ledger"]
    led["rain_mm"] = round(led["rain_mm"] + rain_mm, 6)
    led["infiltration_mm"] = round(led["infiltration_mm"] + infil, 6)
    led["runoff_mm"] = round(led["runoff_mm"] + runoff, 6)
    led["drainage_mm"] = round(led["drainage_mm"] + drain, 6)
    led["et_mm"] = round(led["et_mm"] + et, 6)
    led["overflow_mm"] = round(led["overflow_mm"] + overflow, 6)
    state["mud_index"] = round(mud_index(state), 4)
    return state


def mud_index(state: dict) -> float:
    sp = SOILS[state["soil"]]
    if sp["mud_mult"] <= 0:
        return 0.0
    theta, fc, por = state["theta"], sp["field_capacity"], sp["porosity"]
    if por <= fc:
        return 0.0
    s = max(0.0, min(1.0, (theta - fc) / (por - fc)))
    return min(1.0, (s ** 1.3) * sp["mud_mult"] / 1.5)


def sinkage_cm(state: dict, load_kg: float = 1500.0) -> float:
    """Very rough game-scale rut/sinkage estimate: increases with mud and load."""
    base = 0.5 + 4.0 * mud_index(state)
    return round(base * (load_kg / 1500.0) ** 0.6, 3)


def self_test() -> None:
    # Closed bucket with no runoff: storage change == infiltration - drainage - ET; rain == infil + runoff.
    st = new_state("loam", 0.5, initial_theta=0.20)
    initial = st["water_mm"]
    for hour in range(48):
        rain = 12.0 if hour < 6 else 0.0
        temp = 22.0 if hour % 24 > 6 else 8.0
        step(st, rain, temp, pet_mm_day=4.0, dt_h=1.0)
    led = st["ledger"]
    assert abs(led["rain_mm"] - (led["infiltration_mm"] + led["runoff_mm"])) < 1e-6
    assert abs((initial + led["infiltration_mm"]) - (st["water_mm"] + led["drainage_mm"] + led["et_mm"] + led["overflow_mm"])) < 1e-4
    assert st["mud_index"] >= 0.0 and mud_index(st) < 1.0
    # Heavy sustained rain on clay should saturate and produce runoff.
    clay = new_state("clay", 0.5, initial_theta=0.30)
    for _ in range(24):
        step(clay, 30.0, 15.0, 2.0, 1.0)
    assert clay["theta"] <= SOILS["clay"]["porosity"] + 1e-9
    assert clay["ledger"]["runoff_mm"] > 0 and mud_index(clay) > 0.05
    # Frozen soil suppresses infiltration.
    fr = new_state("loam", 0.5, initial_theta=0.25)
    step(fr, 10.0, -5.0, 1.0, 1.0)
    assert fr["frozen"] and fr["ledger"]["runoff_mm"] > 8.0
    # Determinism
    def run():
        s = new_state("sand", 0.3, 0.12)
        for i in range(12):
            step(s, 20.0 if i % 3 == 0 else 0.0, 20.0, 5.0, 1.0)
        return hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()
    assert run() == run()
    # Drainage from saturation down toward field capacity over time.
    wet = new_state("sand", 0.5, initial_theta=0.38)
    for _ in range(10):
        step(wet, 0.0, 15.0, 0.0, 1.0)
    assert wet["theta"] < 0.38 and wet["ledger"]["drainage_mm"] > 0
    # Mud ordering: clay saturated > loam > rock
    cs = new_state("clay", 0.5, 0.52); ls = new_state("loam", 0.5, 0.46); rs = new_state("rock", 0.5, 0.02)
    assert mud_index(cs) > mud_index(ls) > mud_index(rs) == 0.0
    assert sinkage_cm(cs) > sinkage_cm(ls)
    print("soil_water_balance self-test OK", json.dumps({"loam_final_mm": round(st["water_mm"], 2),
          "clay_mud": round(mud_index(clay), 3), "clay_runoff_mm": round(clay["ledger"]["runoff_mm"], 2)}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
