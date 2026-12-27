#!/usr/bin/env python3
"""Deterministic 2D cellular wildfire spread + severity + recovery curves (game-scaled).

Stdlib only. Naive model for validation and offline pre-planning; not operational fire prediction.
Usage: python cellular_spread.py --self-test
"""
from __future__ import annotations
import argparse, hashlib, json, math, random, sys

# fuel codes: 0 rock/non-fuel, 1 grass, 2 shrub, 3 forest, 4 wetland (wet)
FUEL_BURN = {0: 0.0, 1: 1.0, 2: 1.15, 3: 1.35, 4: 0.25}


def spread(width: int, height: int, fuel: list[int], moisture: list[float],
           elevation: list[float], event: dict, max_steps: int = 120, dt_min: float = 5.0) -> dict:
    if len(fuel) != width * height or len(moisture) != width * height or len(elevation) != width * height:
        raise ValueError("grid arrays length mismatch")
    n = width * height
    wind_speed = float(event["weather"]["wind_m_s"])
    wind_from_deg = float(event["weather"]["wind_direction_deg"])
    # Meteorological "from" converted to downwind vector (to direction).
    wd = math.radians((wind_from_deg + 180.0) % 360.0)
    # grid: +x = east, +y = north (row index increases south; we account with dy_world = -dy)
    wx, wy = math.sin(wd), math.cos(wd)
    sp = event["spread"]
    base_rate = float(sp["base_rate_m_per_min"])  # per minute head rate at reference fuel/moisture
    wind_max = float(sp["wind_factor_max"])
    slope_max = float(sp.get("slope_factor_max", 2.0))
    spot_p = float(sp.get("spotting_probability", 0.0))
    cell_size_m = 10.0
    rng = random.Random(int(event["seed"]))
    state = [0] * n  # 0 unburned, 1 burning, 2 burned
    burn_time = [0.0] * n
    intensity_acc = [0.0] * n
    residence = float(event["severity"]["residence_min_min"])
    for (ix, iy) in event["origin_cells"]:
        idx = iy * width + ix
        if 0 <= idx < n and fuel[idx] != 0:
            state[idx] = 1
            burn_time[idx] = 0.0
    base_moisture = float(event["fuel"]["base_moisture"])
    active_front_cap = int(sp.get("max_active_cells", 200))
    wind_bonus = 1.0 + min(wind_max - 1.0, wind_speed * 0.07)
    steps = 0
    for step in range(max_steps):
        steps += 1
        burning = [i for i in range(n) if state[i] == 1]
        if not burning:
            break
        # occupancy of not-yet-burned cells can be ignited multiple times; aggregate hazard
        ignite: dict[int, float] = {}
        for i in burning:
            x, y = i % width, i // width
            burn_time[i] += dt_min
            fuel_i = fuel[i]
            moist = max(0.02, moisture[i] if moisture[i] > 0 else base_moisture)
            # moisture damping: ~exp(-4.5*(m-0.08)) roughly, dry更快; moisture > 0.35 nearly stops
            damp = max(0.0, 1.0 - (moist - 0.06) / 0.34) ** 1.4
            if damp <= 0.02:
                continue
            # intensity ~ fuel * damp * wind bonus
            inten = FUEL_BURN[fuel_i] * damp * wind_bonus
            intensity_acc[i] += inten * dt_min
            # Spread to neighbours
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < width and 0 <= ny < height):
                        continue
                    j = ny * width + nx
                    if state[j] != 0 or fuel[j] == 0:
                        continue
                    # world direction vector
                    dvec = (dx, -dy)
                    dn = math.hypot(*dvec)
                    ux, uy = dvec[0] / dn, dvec[1] / dn
                    align = ux * wx + uy * wy  # -1..1
                    wind_factor = 1.0 + (wind_max - 1.0) * (0.5 + 0.5 * align) ** 2
                    dz = elevation[j] - elevation[i]
                    slope = dz / (cell_size_m * dn)
                    slope_factor = 1.0 + (slope_max - 1.0) * max(-0.6, min(1.0, slope * 1.5))
                    fuel_factor = FUEL_BURN[fuel[j]] / max(0.25, FUEL_BURN[fuel_i])
                    rate = base_rate * fuel_factor * wind_factor * slope_factor
                    # only spread if burning cell has accumulated some residence
                    progress = min(1.0, burn_time[i] / max(1e-6, (cell_size_m * dn) / max(0.01, rate) / 2.0))
                    rate_cells_per_min = rate / (cell_size_m * dn)
                    p = min(0.95, rate_cells_per_min * dt_min * progress)
                    if p > 0:
                        ignite[j] = 1.0 - (1.0 - ignite.get(j, 0.0)) * (1.0 - p)
            # spotting: tiny chance to ignite distant downwind cells
            if spot_p > 0 and rng.random() < spot_p * dt_min / 60.0:
                dist = rng.randint(3, max(4, min(width, height) // 3))
                sx = int(round(x + wx * dist + rng.uniform(-1.5, 1.5)))
                sy = int(round(y - wy * dist + rng.uniform(-1.5, 1.5)))
                if 0 <= sx < width and 0 <= sy < height:
                    j = sy * width + sx
                    if state[j] == 0 and fuel[j] != 0:
                        ignite[j] = max(ignite.get(j, 0.0), 0.35)
            if burn_time[i] >= residence:
                state[i] = 2
        # apply ignitions, capped active front
        targets = sorted(ignite.items(), key=lambda kv: (-kv[1], kv[0]))
        can_ignite = max(0, active_front_cap - sum(1 for s in state if s == 1))
        for j, p in targets:
            if can_ignite <= 0:
                break
            if state[j] == 0 and rng.random() < p:
                state[j] = 1
                burn_time[j] = 0.0
                can_ignite -= 1
    # Severity for burned cells: intensity relative to max possible
    low_b = float(event["severity"]["low_below"])
    high_b = float(event["severity"]["high_above"])
    sev = [0] * n
    for i in range(n):
        if state[i] == 2:
            # Mean intensity rate relative to a reference high-fuel head fire (fuel factor 3, 1.5x).
            # intensity_acc accumulates inten * dt, so divide by burn time to get mean rate.
            ref_rate = FUEL_BURN[3] * 1.5 * wind_bonus
            mean_rate = intensity_acc[i] / max(1e-6, burn_time[i])
            s = min(1.0, mean_rate / max(1e-6, ref_rate))
            # quantize severity categories from relative mean intensity
            # Reference intensity normalization intentionally differs by fuel/arrival;
            # calibrate thresholds from observed distribution to keep categories meaningful.
            # (Default thresholds are applied relative to the reference head-fire intensity.)
            if s < low_b:
                sev[i] = 1
            elif s > high_b:
                sev[i] = 3
            else:
                sev[i] = 2
    burned = sum(1 for x in state if x == 2)
    payload = {
        "width": width, "height": height, "steps": steps,
        "state": state, "severity": sev,
        "intensity_acc": [round(v, 4) for v in intensity_acc],
        "statistics": {
            "burned_cells": burned, "burned_fraction": round(burned / max(1, n), 4),
            "low": sum(1 for v in sev if v == 1), "medium": sum(1 for v in sev if v == 2),
            "high": sum(1 for v in sev if v == 3),
            "active_front_cap": active_front_cap,
        },
    }
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    payload["sha256"] = hashlib.sha256(canon).hexdigest()
    return payload


def recovery_progress(days_since: float, phase_days: list[float], severity: int,
                      seed_nearby: bool, moisture_factor: float = 1.0) -> float:
    """Return 0..1 progress through succession; severity and seed source modulate rate."""
    if days_since <= 0:
        return 0.0
    penalty = {0: 1.0, 1: 1.0, 2: 0.85, 3: 0.65}.get(severity, 0.85)
    seed_mod = 1.0 if seed_nearby else 0.45
    # Time-warp: progress through phases with logistic-like easing near each boundary.
    total = sum(phase_days)
    eff_days = days_since * penalty * seed_mod * max(0.2, moisture_factor)
    p = 0.0; acc = 0.0
    for pd in phase_days:
        acc += pd
        if eff_days >= acc:
            p += 1.0
        else:
            frac = max(0.0, (eff_days - (acc - pd)) / pd)
            p += frac
            break
    return round(min(1.0, p / len(phase_days)), 4)


def self_test() -> None:
    w, h = 29, 25
    n = w * h
    fuel = [3] * n
    moist = [0.07 if (i % w) < 8 else (0.20 if (i % w) < 11 else 0.30) for i in range(n)]
    elev = [0.0] * n
    # barrier strip of rock at x=14 except one gap at y=20..22
    for y in range(h):
        for x in range(w):
            if x == 14 and not (20 <= y <= 22):
                fuel[y * w + x] = 0
    event = json.loads((__import__("pathlib").Path(__file__).parent / "disturbance-event.json").read_text(encoding="utf-8"))
    event["origin_cells"] = [[5, 12]]
    event["weather"]["wind_m_s"] = 11.0
    event["weather"]["wind_direction_deg"] = 270.0  # wind from west -> spreads east (+x)
    event["seed"] = 1234
    a = spread(w, h, fuel, moist, elev, event, max_steps=80)
    b = spread(w, h, fuel, moist, elev, event, max_steps=80)
    assert a["sha256"] == b["sha256"], "deterministic"
    assert a["statistics"]["burned_cells"] > 10
    # Eastward elongation: mean x of burned cells > origin x + 3
    burned = [(i % w, i // w) for i, s in enumerate(a["state"]) if s == 2]
    mean_x = sum(x for x, y in burned) / len(burned)
    mean_y = sum(y for x, y in burned) / len(burned)
    assert mean_x > 5 + 3, f"wind-aligned elongation (mean_x={mean_x:.1f})"
    assert abs(mean_x - 5) > abs(mean_y - 12), "spread should be more eastward than crosswind"
    # Barrier: no burned cell at x=14 outside gaps
    blocked = sum(1 for i, s in enumerate(a["state"]) if s == 2 and (i % w) == 14 and not (20 <= (i // w) <= 22))
    assert blocked == 0, "non-fuel barrier must not burn"
    assert a["statistics"]["high"] + a["statistics"]["low"] > 0
    # Recovery monotonic and bounded; seed source helps
    ph = [540, 2900, 11000, 33000]
    r1 = recovery_progress(1000, ph, 3, True)
    r2 = recovery_progress(10000, ph, 3, True)
    r3 = recovery_progress(10000, ph, 3, False)
    assert 0 <= r1 <= r2 <= 1.0
    assert r3 < r2, "no seed source slows recovery"
    assert recovery_progress(-1, ph, 1, True) == 0.0
    print("cellular_spread self-test OK", a["sha256"][:16], a["statistics"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
