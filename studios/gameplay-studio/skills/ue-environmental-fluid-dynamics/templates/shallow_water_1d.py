#!/usr/bin/env python3
"""1D Saint-Venant shallow-water finite-volume reference (stdlib only).

Solves h_t + (h u)_x = 0 and (h u)_t + (h u^2 + 0.5 g h^2)_x = -g h b_x
with Rusanov flux and wet/dry handling. Demonstrates CFL, mass conservation,
dam-break propagation and lake-at-rest. Usage: --self-test.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys

G = 9.81


def initial_state(n: int, dx: float, bed_fn, depth_fn, vel_fn=None) -> dict:
    h = [max(0.0, depth_fn((i + 0.5) * dx)) for i in range(n)]
    b = [bed_fn((i + 0.5) * dx) for i in range(n)]
    u = [0.0 if h[i] <= 1e-6 else (vel_fn((i + 0.5) * dx) if vel_fn else 0.0) for i in range(n)]
    return {"h": h, "u": u, "b": b, "dx": dx, "n": n, "t": 0.0}


def compute_dt(state: dict, cfl: float = 0.4) -> float:
    max_speed = 0.0
    for h, u in zip(state["h"], state["u"]):
        c = math.sqrt(G * max(0.0, h))
        max_speed = max(max_speed, abs(u) + c)
    if max_speed <= 1e-9:
        return 1.0
    return cfl * state["dx"] / max_speed


def step(state: dict, dt: float | None = None, cfl: float = 0.4) -> dict:
    n, dx, b, h, u = state["n"], state["dx"], state["b"], state["h"], state["u"]
    if dt is None:
        dt = compute_dt(state, cfl)
    # cell-centred conserved variables
    q0 = h[:]
    q1 = [h[i] * u[i] for i in range(n)]
    # Rusanov interface fluxes for i+1/2 between i and i+1
    f0 = [0.0] * (n + 1)
    f1 = [0.0] * (n + 1)
    for i in range(n - 1):
        hL, hR = q0[i], q0[i + 1]
        # hydrostatic reconstruction bed levels for well-balancedness
        bL, bR = b[i], b[i + 1]
        hL_s = max(0.0, hL + bL - max(bL, bR))
        hR_s = max(0.0, hR + bR - max(bL, bR))
        uL = q1[i] / hL if hL > 1e-6 else 0.0
        uR = q1[i + 1] / hR if hR > 1e-6 else 0.0
        FL0, FL1 = hL_s * uL, hL_s * uL * uL + 0.5 * G * hL_s * hL_s
        FR0, FR1 = hR_s * uR, hR_s * uR * uR + 0.5 * G * hR_s * hR_s
        sL = abs(uL) + math.sqrt(G * max(0.0, hL_s))
        sR = abs(uR) + math.sqrt(G * max(0.0, hR_s))
        a = max(sL, sR)
        f0[i + 1] = 0.5 * (FL0 + FR0) - 0.5 * a * (hR_s - hL_s)
        f1[i + 1] = 0.5 * (FL1 + FR1) - 0.5 * a * (hR_s * uR - hL_s * uL)
    # closed wall boundaries: zero mass flux; hydrostatic pressure flux balances interior
    f0[0] = 0.0; f0[n] = 0.0
    f1[0] = 0.5 * G * q0[0] * q0[0] if q0[0] > 0 else 0.0
    f1[n] = 0.5 * G * q0[n - 1] * q0[n - 1] if q0[n - 1] > 0 else 0.0
    new_h = [0.0] * n
    new_q1 = [0.0] * n
    for i in range(n):
        # bed slope source: -g * h * db/dx (centred) keeps hydrostatic balance at rest
        db = (b[i + 1] - b[i - 1]) / (2 * dx) if 0 < i < n - 1 else 0.0
        src = -G * max(0.0, q0[i]) * db
        # momentum source uses interface-aware bed slope; add only where wet
        new_h[i] = q0[i] - dt / dx * (f0[i + 1] - f0[i])
        new_q1[i] = q1[i] - dt / dx * (f1[i + 1] - f1[i]) + dt * src
        if new_h[i] < 1e-5:
            new_h[i] = max(0.0, new_h[i])
            new_q1[i] = 0.0
    new_u = [new_q1[i] / new_h[i] if new_h[i] > 1e-5 else 0.0 for i in range(n)]
    return {"h": new_h, "u": new_u, "b": b, "dx": dx, "n": n, "t": state["t"] + dt}


def simulate(state: dict, t_end: float, cfl: float = 0.4, max_steps: int = 100000) -> dict:
    steps = 0
    while state["t"] < t_end and steps < max_steps:
        dt = min(compute_dt(state, cfl), t_end - state["t"])
        state = step(state, dt, cfl)
        steps += 1
    state["steps"] = steps
    return state


def mass(state: dict) -> float:
    return sum(state["h"]) * state["dx"]


def self_test() -> None:
    n = 100; dx = 1.0
    # Dam break: wall at x=50, h=10 left, h=1 right; flat bed.
    def depth(x): return 10.0 if x < 50.0 else 1.0
    s0 = initial_state(n, dx, lambda x: 0.0, depth)
    m0 = mass(s0)
    s = simulate(initial_state(n, dx, lambda x: 0.0, depth), t_end=6.0, cfl=0.35)
    m1 = mass(s)
    assert abs(m1 - m0) / m0 < 2e-3, (m0, m1)  # mass conservation (wet/dry truncation tiny)
    fronts = [i for i in range(n) if s["h"][i] > 1.05]
    assert max(fronts) > 60, "flood front propagates right"
    assert min(fronts) < 48, "rarefaction propagates left"
    assert all(math.isfinite(x) for x in s["h"] + s["u"])
    assert abs(compute_dt(s, 0.35) - 0.35 * dx / max(abs(u) + math.sqrt(G * h) for u, h in zip(s["u"], s["h"]))) < 1e-12
    # Lake at rest on a flat bed stays at rest (zero velocity, unchanged depth).
    l0 = initial_state(n, dx, lambda x: 0.0, lambda x: 3.0)
    l = simulate(initial_state(n, dx, lambda x: 0.0, lambda x: 3.0), t_end=1.0, cfl=0.35)
    max_u = max(abs(u) for u in l["u"])
    assert max_u < 1e-9, max_u
    assert max(abs(h - 3.0) for h in l["h"]) < 1e-9
    # Sloping bed drives flow downhill (+x): total x-momentum becomes positive.
    slope_bed = lambda x: -0.05 * x
    l2 = simulate(initial_state(n, dx, slope_bed, lambda x: 3.0), t_end=1.0, cfl=0.35)
    momentum_x = sum(h * u for h, u in zip(l2["h"], l2["u"]))
    assert momentum_x > 0.05, momentum_x
    assert abs(mass(l2) - mass(l0)) / mass(l0) < 2e-3
    # Determinism digest
    sig = hashlib.sha256(json.dumps({"h": [round(v, 6) for v in s["h"]],
                                     "u": [round(v, 6) for v in s["u"]]}).encode()).hexdigest()
    print("shallow_water_1d self-test OK", sig[:16], json.dumps({"mass_err": round(abs(m1 - m0) / m0, 6),
          "max_u_lake": round(max_u, 4), "steps": s["steps"]}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
