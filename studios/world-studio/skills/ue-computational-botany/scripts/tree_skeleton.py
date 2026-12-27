#!/usr/bin/env python3
"""Deterministic plant skeleton generator: trunk + space-colonization crown + taper.

Stdlib only. Outputs JSON (nodes, edges, leaves, bounds, seed, sha256).
Usage:
  python tree_skeleton.py --self-test
  python tree_skeleton.py species-profile.json --seed 17 --out skeleton.json
"""
from __future__ import annotations
import argparse, hashlib, json, math, random, sys
from pathlib import Path


def _splitmix(seed: int, index: int) -> int:
    x = (seed * 0x9E3779B97F4A7C15 + index * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x ^= x >> 30
    x = (x * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x ^= x >> 27
    x = (x * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    x ^= x >> 31
    return x & 0xFFFFFFFFFFFFFFFF


def _unit(v: list[float]) -> list[float]:
    n = math.sqrt(sum(c * c for c in v))
    return [c / n for c in v] if n > 1e-12 else [0.0, 0.0, 1.0]


def generate(profile: dict, seed: int | None = None) -> dict:
    seed = int(profile.get("seed", 17) if seed is None else seed)
    rng = random.Random(_splitmix(seed, 1))
    H = float(profile["height_m"])
    R0 = float(profile["trunk_radius_m"])
    Cr = float(profile["crown_radius_m"])
    step = float(profile.get("step_m", 0.35))
    min_step = float(profile.get("min_step_m", 0.16))
    influence = float(profile.get("influence_radius_m", 1.8))
    kill = float(profile.get("kill_distance_m", 0.65))
    n_attr = int(profile.get("attractor_count", 420))
    max_iter = int(profile.get("max_iterations", 70))
    trop = profile.get("tropism", {})
    g_trop = float(trop.get("gravity", -0.12))
    up_trop = float(trop.get("up", 0.25))
    jitter = float(trop.get("jitter", 0.10))

    # Trunk is pre-grown from z=0.08H to 0.45H with slight lean.
    nodes: list[list[float]] = [[0.0, 0.0, 0.0]]
    parent: list[int] = [-1]
    crown_base = 0.40 * H
    trunk_top = 0.48 * H
    trunk_segments = 6
    for k in range(1, trunk_segments + 1):
        z = trunk_top * k / trunk_segments
        lean = 0.03 * H * (k / trunk_segments)
        nodes.append([lean, 0.0, z])
        parent.append(len(nodes) - 2)
    trunk_end = len(nodes) - 1
    node_level = [0] * len(nodes)

    # Attractors in an ellipsoidal crown volume above crown_base.
    crown_center_z = crown_base + 0.5 * (H * float(profile.get("crown_dome_height_ratio", 0.85)) - crown_base)
    crown_h = max(H - crown_base, 0.5)
    attractors: list[list[float]] = []
    tries = 0
    while len(attractors) < n_attr and tries < n_attr * 30:
        tries += 1
        x = rng.uniform(-1, 1)
        y = rng.uniform(-1, 1)
        z = rng.uniform(0, 1)
        rr = x * x + y * y
        if rr > 1.0:
            continue
        # Denser near outer envelope (light exposure), fewer deep inside.
        radial = rr ** 0.5
        if radial < 0.35 and rng.random() < 0.7:
            continue
        radial_scale = 0.45 + 0.55 * (radial ** 0.5)
        rz = 0.35 + 0.65 * (z ** 0.5)
        attractors.append([
            x * Cr * radial_scale,
            y * Cr * radial_scale,
            crown_base + z * crown_h * rz,
        ])
    alive = [True] * len(attractors)

    def add_node(p: list[float], q: list[float], level: int) -> int:
        nodes.append(q)
        parent.append(p_idx)
        node_level.append(level)
        return len(nodes) - 1

    # Space colonization iterations.
    for it in range(max_iter):
        growth: dict[int, list[float]] = {}
        any_alive = False
        for ai, a in enumerate(attractors):
            if not alive[ai]:
                continue
            any_alive = True
            best_d = influence * influence
            best_i = -1
            for ni, n in enumerate(nodes):
                dx = a[0] - n[0]; dy = a[1] - n[1]; dz = a[2] - n[2]
                d2 = dx * dx + dy * dy + dz * dz
                if d2 < best_d:
                    best_d = d2; best_i = ni
            if best_i < 0:
                continue
            n = nodes[best_i]
            v = [a[0] - n[0], a[1] - n[1], a[2] - n[2]]
            u = _unit(v)
            g = growth.setdefault(best_i, [0.0, 0.0, 0.0])
            g[0] += u[0]; g[1] += u[1]; g[2] += u[2]
        if not any_alive:
            break
        grew = False
        new_ids: list[tuple[int, list[float]]] = []
        for ni in sorted(growth):
            g = growth[ni]
            u = _unit(g)
            # Tropisms: up bias + gravity droop + bounded jitter.
            d = [
                u[0] + up_trop * (1.0 - min(1.0, nodes[ni][2] / max(H, 1e-6))) * 0.3 + rng.uniform(-jitter, jitter),
                u[1] + up_trop * 0.3 * u[0] + rng.uniform(-jitter, jitter),
                u[2] + g_trop * 0.3 + up_trop * 0.2 + rng.uniform(-jitter, jitter),
            ]
            d = _unit(d)
            # Keep segments mostly outward/upward, not straight down.
            if d[2] < -0.35:
                d[2] = -0.35
                d = _unit(d)
            base = nodes[ni]
            s = step * (0.75 + 0.5 * min(1.0, abs(u[2]) + 0.3))
            q = [base[0] + d[0] * s, base[1] + d[1] * s, base[2] + d[2] * s]
            if q[2] > H * 1.05:
                q[2] = H * 1.05
            lvl = min(int(profile.get("levels", 4)), node_level[ni] + 1 if ni != trunk_end else 1)
            # Branch level by radial distance from trunk/branch origin for clarity.
            p_idx = ni
            idx = len(nodes) + len(new_ids)
            new_ids.append((idx, q))
            # record for later parent assignment (handled below)
            new_ids[-1] = (idx, q, ni, lvl)
            grew = True
        if not grew:
            break
        for idx, q, pidx, lvl in new_ids:
            nodes.append(q)
            parent.append(pidx)
            node_level.append(lvl)
        # kill attractors near any node
        for ai, a in enumerate(attractors):
            if not alive[ai]:
                continue
            for n in nodes:
                dx = a[0] - n[0]; dy = a[1] - n[1]; dz = a[2] - n[2]
                if dx * dx + dy * dy + dz * dz < kill * kill:
                    alive[ai] = False
                    break
        remaining = sum(alive)
        if remaining == 0:
            break
        step = max(min_step, step * 0.965)

    edges = [[parent[i], i] for i in range(1, len(nodes))]
    # Taper via pipe model: terminal nodes start thin; parents get sqrt(sum child^2).
    children: list[list[int]] = [[] for _ in nodes]
    for p, c in edges:
        children[p].append(c)
    radius = [0.0] * len(nodes)
    for i in range(len(nodes) - 1, -1, -1):
        if not children[i]:
            # twig radius scales with distance from trunk/level
            radius[i] = max(0.012, 0.035 * R0 * (1.4 - 0.15 * min(node_level[i], 6)))
        else:
            s2 = sum(radius[c] * radius[c] for c in children[i])
            radius[i] = max(0.014, math.sqrt(s2))
    # Enforce trunk radius: scale all radii so trunk base matches R0 roughly.
    base_r = radius[0] if radius[0] > 1e-6 else 1.0
    scale = R0 / base_r
    radius = [round(r * scale, 5) for r in radius]
    # Leaf anchors: terminal and near-terminal nodes above crown_base, subsampled deterministically.
    leaf_candidates = [i for i in range(1, len(nodes)) if nodes[i][2] >= crown_base * 0.85 and (not children[i] or len(children[i]) == 1)]
    rng.shuffle(leaf_candidates)
    max_cards = int(profile.get("lods", {}).get("LOD0", {}).get("leaf_cards", 240))
    leaves = []
    for i in leaf_candidates[:max_cards]:
        n = nodes[i]
        # inward/upward-facing leaf normal bias plus outward offset
        out = _unit([n[0], n[1], 0.35 * max(0.1, n[2] - crown_base)])
        leaves.append({
            "node": i,
            "position": [round(n[0] + out[0] * 0.15, 4), round(n[1] + out[1] * 0.15, 4), round(n[2] + out[2] * 0.15, 4)],
            "direction": [round(out[0], 4), round(out[1], 4), round(out[2], 4)],
            "size_m": round(float(profile.get("leaf_card_size_m", 0.55)) * rng.uniform(0.75, 1.25), 4),
        })
    xs = [n[0] for n in nodes]; ys = [n[1] for n in nodes]; zs = [n[2] for n in nodes]
    payload = {
        "schema_version": "1.0",
        "species_id": profile.get("id", "unknown"),
        "seed": seed,
        "units": "metres",
        "nodes": [[round(c, 5) for c in n] for n in nodes],
        "edges": edges,
        "node_level": node_level,
        "radii_m": radius,
        "leaves": leaves,
        "statistics": {
            "node_count": len(nodes), "edge_count": len(edges), "leaf_count": len(leaves),
            "max_level": max(node_level), "attractors_total": len(attractors),
            "attractors_reached": sum(1 for x in alive if not x),
        },
        "bounds_m": {"min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
                     "max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]},
    }
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    payload["sha256"] = hashlib.sha256(canon).hexdigest()
    return payload


def validate_schema(sk: dict) -> list[str]:
    errs = []
    if sk.get("schema_version") != "1.0":
        errs.append("schema_version")
    n = len(sk.get("nodes", []))
    if n < 5:
        errs.append("too few nodes")
    if len(sk.get("radii_m", [])) != n:
        errs.append("radii length mismatch")
    if len(sk.get("node_level", [])) != n:
        errs.append("node_level length mismatch")
    for p, c in sk.get("edges", []):
        if not (0 <= p < n and 0 <= c < n and p != c):
            errs.append("invalid edge")
            break
    for i, (p, r) in enumerate(zip(sk.get("edges", []), sk.get("radii_m", [])[1:])):
        pass
    if any(not (r > 0) for r in sk.get("radii_m", [])):
        errs.append("non-positive radius")
    # parent-before-child ordering
    for p, c in sk.get("edges", []):
        if p >= c:
            errs.append("edge not parent-before-child")
            break
    # radii taper: parent >= child * 0.98
    for p, c in sk.get("edges", []):
        if sk["radii_m"][p] + 1e-9 < sk["radii_m"][c]:
            errs.append("radius does not taper")
            break
    if any(not math.isfinite(v) for n in sk.get("nodes", []) for v in n):
        errs.append("non-finite node")
    return errs


def self_test() -> None:
    prof = json.loads((Path(__file__).resolve().parent.parent / "templates" / "species-profile.json").read_text(encoding="utf-8"))
    a = generate(prof, seed=17)
    b = generate(prof, seed=17)
    c = generate(prof, seed=99)
    assert a["sha256"] == b["sha256"], "deterministic"
    assert a["sha256"] != c["sha256"], "seed changes output"
    errs = validate_schema(a)
    assert not errs, errs
    st = a["statistics"]
    assert st["node_count"] > 20 and st["leaf_count"] > 0
    assert a["bounds_m"]["max"][2] > 0.4 * prof["height_m"]
    print("tree_skeleton self-test OK", a["sha256"][:16], st)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("profile", nargs="?")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.profile:
        self_test()
        return 0
    prof = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    sk = generate(prof, args.seed)
    errs = validate_schema(sk)
    if errs:
        print("validation failed:", errs, file=sys.stderr)
        return 1
    text = json.dumps(sk, indent=1)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
