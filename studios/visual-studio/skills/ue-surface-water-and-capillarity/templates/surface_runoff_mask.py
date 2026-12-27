#!/usr/bin/env python3
"""Deterministic depression-fill + runoff mask for a small synthetic heightfield.

Self-contained (stdlib only). Usage:
  python surface_runoff_mask.py --self-test
  python surface_runoff_mask.py input.json   # {"width":w,"height":h,"heights":[...],"rain_mm":30}
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys


def priority_flood(heights: list[float], w: int, h: int) -> tuple[list[float], list[float]]:
    """Priority-flood depression fill with epsilon slope; returns (filled, depth)."""
    import heapq
    n = w * h
    filled = [math.inf] * n
    visited = [False] * n
    heap: list[tuple[float, int]] = []
    for x in range(w):
        for y in (0, h - 1):
            i = y * w + x
            filled[i] = heights[i]
            heapq.heappush(heap, (heights[i], i))
            visited[i] = True
    for y in range(h):
        for x in (0, w - 1):
            i = y * w + x
            if not visited[i]:
                filled[i] = heights[i]
                heapq.heappush(heap, (heights[i], i))
                visited[i] = True
    eps = 1e-4
    while heap:
        z, i = heapq.heappop(heap)
        x, y = i % w, i // w
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                j = ny * w + nx
                if not visited[j]:
                    visited[j] = True
                    nz = max(heights[j], z + eps)
                    filled[j] = nz
                    heapq.heappush(heap, (nz, j))
    depth = [max(0.0, filled[i] - heights[i]) for i in range(n)]
    return filled, depth


def flow_directions(heights: list[float], w: int, h: int) -> list[int]:
    """D8 steepest descent indices (-1 for sinks/boundary)."""
    out = [-1] * (w * h)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            best = 0.0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        dist = math.hypot(dx, dy)
                        slope = (heights[i] - heights[ny * w + nx]) / dist
                        if slope > best:
                            best = slope
                            out[i] = ny * w + nx
    return out


def accumulate(heights: list[float], w: int, h: int) -> list[float]:
    """D8 flow accumulation (number of upstream cells) via topological order."""
    n = w * h
    nxt = flow_directions(heights, w, h)
    indeg = [0] * n
    for j in nxt:
        if j >= 0:
            indeg[j] += 1
    acc = [1.0] * n
    stack = [i for i in range(n) if indeg[i] == 0]
    while stack:
        i = stack.pop()
        j = nxt[i]
        if j >= 0:
            acc[j] += acc[i]
            indeg[j] -= 1
            if indeg[j] == 0:
                stack.append(j)
    return acc


def analyze(width: int, height: int, heights: list[float], rain_mm: float = 30.0) -> dict:
    if len(heights) != width * height:
        raise ValueError("heights length mismatch")
    if width < 3 or height < 3:
        raise ValueError("grid must be at least 3x3")
    filled, depth = priority_flood(heights, width, height)
    acc = accumulate(heights, width, height)
    fill_volume = sum(depth)
    # Simple ponding ledger: water available = rain (mm) * area, fill volume in metres on unit cells.
    available = rain_mm / 1000.0 * width * height
    retained = min(fill_volume, available)
    overflow = max(0.0, available - retained)
    mask = [round(min(1.0, d / 0.25), 4) for d in depth]
    payload = {
        "width": width, "height": height, "rain_mm": rain_mm,
        "depression_depth_m": [round(d, 5) for d in depth],
        "filled_m": [round(z, 5) for z in filled],
        "flow_accumulation": [round(a, 3) for a in acc],
        "puddle_mask": mask,
        "ledger": {"available_m3": round(available, 5), "retained_m3": round(retained, 5),
                   "overflow_m3": round(overflow, 5)},
    }
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    payload["sha256"] = hashlib.sha256(canon).hexdigest()
    return payload


def self_test() -> None:
    w = h = 9
    heights = [0.0] * (w * h)
    # bowl with a rim: centre low, outlet channel at right edge
    for y in range(h):
        for x in range(w):
            r = math.hypot(x - 4, y - 4)
            heights[y * w + x] = round(0.02 * r * r, 4)
    for y in range(3, 6):
        heights[y * w + 8] = 0.10
    a = analyze(w, h, heights, rain_mm=40)
    b = analyze(w, h, heights, rain_mm=40)
    assert a["sha256"] == b["sha256"], "deterministic digest"
    centre = 4 * w + 4
    assert a["depression_depth_m"][centre] > 0, "centre must pond"
    assert a["depression_depth_m"][0] == 0, "boundary does not pond artificially"
    assert a["ledger"]["retained_m3"] <= a["ledger"]["available_m3"] + 1e-9
    assert all(0.0 <= m <= 1.0 for m in a["puddle_mask"])
    # flat plateau has no interior depression
    flat = analyze(5, 5, [0.0] * 25, rain_mm=10)
    assert max(flat["depression_depth_m"]) < 1e-3
    print("surface_runoff_mask self-test OK", a["sha256"][:16])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--rain-mm", type=float, default=30.0)
    args = ap.parse_args()
    if args.self_test or not args.input:
        self_test()
        return 0
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    out = analyze(int(data["width"]), int(data["height"]), [float(v) for v in data["heights"]],
                  float(data.get("rain_mm", args.rain_mm)))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
