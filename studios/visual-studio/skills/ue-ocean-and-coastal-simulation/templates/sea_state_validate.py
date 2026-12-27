#!/usr/bin/env python3
"""Validate sea-state presets and Gerstner steepness budget. Stdlib only."""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path

G = 9.81


def deep_period(wavelength_m: float) -> float:
    return math.sqrt(2 * math.pi * wavelength_m / G)


def deep_wavelength(period_s: float) -> float:
    return G * period_s * period_s / (2 * math.pi)


def steepness_budget(waves: list[dict]) -> float:
    """Total Gerstner choppiness proxy: sum(weight_i * k_i * A_i).
    Keep <= ~0.95 to avoid looping/self-intersecting crests. weight defaults to 1."""
    total = 0.0
    for wv in waves:
        a = float(wv["amplitude_m"])
        lam = float(wv["wavelength_m"])
        k = 2 * math.pi / lam
        weight = float(wv.get("weight", 1.0))
        total += weight * k * a
    return total


def validate(preset: dict) -> list[str]:
    errs: list[str] = []
    req = ["name", "wind_m_s", "hs_m", "tp_s", "direction_deg", "waves", "foam_bias"]
    for k in req:
        if k not in preset:
            errs.append(f"missing {k}")
    if errs:
        return errs
    if not (0 <= preset["wind_m_s"] <= 60):
        errs.append("wind_m_s out of range 0..60")
    if not (0 < preset["hs_m"] <= 20):
        errs.append("hs_m out of range")
    if not (0 < preset["tp_s"] <= 25):
        errs.append("tp_s out of range")
    if not (0 <= preset["foam_bias"] <= 1):
        errs.append("foam_bias out of range")
    waves = preset["waves"]
    if not (1 <= len(waves) <= 32):
        errs.append("waves must be 1..32")
    for i, wv in enumerate(waves):
        if wv.get("amplitude_m", 0) <= 0 or wv.get("wavelength_m", 0) <= 0:
            errs.append(f"wave {i} amplitude/wavelength must be > 0")
    if not errs:
        budget = steepness_budget(waves)
        if budget > 0.95:
            errs.append(f"steepness budget {budget:.3f} > 0.95 (loops/self-intersection risk)")
        # Hs consistency: 4*sqrt(m0), m0 = 0.5*sum(A_i^2) for random-phase components.
        m0 = 0.5 * sum(float(w["amplitude_m"]) ** 2 for w in waves)
        hs_est = 4.0 * math.sqrt(m0)
        if abs(hs_est - preset["hs_m"]) > max(0.5, 0.6 * preset["hs_m"]):
            errs.append(f"Hs estimate {hs_est:.2f} m differs from hs_m {preset['hs_m']}")
        lp = deep_wavelength(preset["tp_s"])
        dom = max(waves, key=lambda w: w["amplitude_m"] ** 2)
        if not (0.35 <= float(dom["wavelength_m"]) / lp <= 2.5):
            errs.append(f"dominant wavelength {dom['wavelength_m']} inconsistent with Tp {preset['tp_s']} (Lp={lp:.1f} m)")
    return errs


def demo_preset() -> dict:
    tp = 6.0
    lp = deep_wavelength(tp)
    waves = []
    n = 8
    for i in range(n):
        lam = lp / (1.0 + 0.35 * i)
        amp = (0.36 / (1 + i * 0.55))
        waves.append({"amplitude_m": round(amp, 3), "wavelength_m": round(lam, 2)})
    m0 = 0.5 * sum(w["amplitude_m"] ** 2 for w in waves)
    return {"name": "moderate", "wind_m_s": 8.5, "hs_m": round(4 * math.sqrt(m0), 2),
            "tp_s": tp, "direction_deg": 225.0, "foam_bias": 0.35, "waves": waves}


def self_test() -> None:
    p = demo_preset()
    assert validate(p) == [], validate(p)
    assert steepness_budget(p["waves"]) <= 0.95
    bad = dict(p, waves=[dict(w, amplitude_m=w["amplitude_m"] * 4) for w in p["waves"]])
    assert any("steepness" in e for e in validate(bad))
    bad2 = dict(p, hs_m=12.0)
    assert validate(bad2)
    # dispersion sanity: L=50m -> T~5.66s
    assert abs(deep_period(50.0) - 5.66) < 0.02
    assert abs(deep_wavelength(10.0) - 156.0) < 1.0
    print("sea_state_validate self-test OK", json.dumps(p)[:60])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("preset", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.preset:
        self_test()
        return 0
    data = json.loads(Path(args.preset).read_text(encoding="utf-8"))
    presets = data["presets"] if isinstance(data, dict) and "presets" in data else [data]
    failed = 0
    for p in presets:
        errs = validate(p)
        print(p.get("name", "?"), "OK" if not errs else "FAIL: " + "; ".join(errs))
        failed += bool(errs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
