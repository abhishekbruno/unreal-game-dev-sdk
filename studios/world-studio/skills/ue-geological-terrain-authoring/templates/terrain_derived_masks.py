#!/usr/bin/env python3
"""Derive slope/geology layer masks from a terrain_hydrology_analyze report.

Usage:
  python terrain_derived_masks.py <hydrology-report.json> --out masks.json
      [--cell-size 1.0] [--river-threshold N] [--alluvium-accum-ref N]
      [--cliff-min-deg 32] [--cliff-max-deg 55] [--ridge-quantile 0.85]

Reads filled_heights (or heights) and optional accumulation from a raw report,
an MCP tool result wrapper, or a saved JSON-RPC response. Outputs normalized
weights in 0..1 intended as planning inputs for Landscape layer painting,
PCG filters and material parameters - not native Landscape weight assets.
Standard library only.
"""
import argparse
import json
import math
import sys
from pathlib import Path


def unpack_report(doc):
    if isinstance(doc, dict) and "result" in doc and isinstance(doc["result"], dict):
        result = doc["result"]
        if "structuredContent" in result:
            doc = result["structuredContent"]
        elif "content" in result and result["content"]:
            doc = result["content"][0].get("text", doc)
    if isinstance(doc, dict) and "data" in doc and isinstance(doc["data"], (dict, str)):
        doc = doc["data"]
    if isinstance(doc, str):
        doc = json.loads(doc)
    if not isinstance(doc, dict):
        raise ValueError("not a JSON report object")
    width, height = int(doc.get("width", 0)), int(doc.get("height", 0))
    heights = doc.get("filled_heights", doc.get("heights"))
    if heights is None:
        raise ValueError("report needs filled_heights or heights")
    if width < 2 or height < 2 or width > 257 or height > 257:
        raise ValueError("width/height must be in 2..=257")
    if len(heights) != width * height:
        raise ValueError("height array length does not match width * height")
    values = [float(v) for v in heights]
    if any(not math.isfinite(v) for v in values):
        raise ValueError("non-finite height")
    accumulation = doc.get("accumulation")
    if accumulation is not None:
        if len(accumulation) != width * height:
            raise ValueError("accumulation length mismatch")
        accumulation = [int(v) for v in accumulation]
    return width, height, values, accumulation, doc


def smoothstep(edge0, edge1, x):
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def quantile(sorted_values, q):
    if not sorted_values:
        return 0.0
    pos = q * (len(sorted_values) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return sorted_values[lo]
    return sorted_values[lo] * (hi - pos) + sorted_values[hi] * (pos - lo)


def compute(width, height, heights, accumulation, cell_size, river_threshold,
            alluvium_accum_ref, cliff_min, cliff_max, ridge_q):
    cells = width * height
    slope = [0.0] * cells
    for y in range(height):
        for x in range(width):
            i = y * width + x
            x0, x1 = max(0, x - 1), min(width - 1, x + 1)
            y0, y1 = max(0, y - 1), min(height - 1, y + 1)
            dx = (heights[y * width + x1] - heights[y * width + x0]) / ((x1 - x0) * cell_size)
            dy = (heights[y1 * width + x] - heights[y0 * width + x]) / ((y1 - y0) * cell_size)
            steepest = max(abs(dx), abs(dy))
            slope[i] = math.degrees(math.atan(steepest))
    sorted_heights = sorted(heights)
    ridge_height = quantile(sorted_heights, ridge_q)
    top_height = max(heights)
    river_cells = 0
    masks = {"slope_deg": [round(v, 4) for v in slope],
             "cliff": [], "alluvium": [], "river": [], "ridge": [], "sediment_fan": []}
    for i in range(cells):
        deg = slope[i]
        cliff = smoothstep(cliff_min, cliff_max, deg)
        low_slope = 1.0 - smoothstep(4.0, 12.0, deg)
        if accumulation is not None:
            supply = smoothstep(alluvium_accum_ref * 0.5, alluvium_accum_ref * 1.5, accumulation[i])
            is_river = 1.0 if accumulation[i] >= river_threshold else 0.0
            fan = (smoothstep(4.0, 8.0, deg) * (1.0 - smoothstep(14.0, 22.0, deg))
                   * smoothstep(alluvium_accum_ref, alluvium_accum_ref * 3.0, accumulation[i]))
        else:
            supply = 0.35
            is_river = 0.0
            fan = 0.0
        alluvium = low_slope * supply * (1.0 - is_river)
        height_weight = smoothstep(ridge_height, max(ridge_height + 1e-9, top_height), heights[i])
        crest = 1.0 - smoothstep(15.0, 35.0, deg)
        ridge = height_weight * crest * (1.0 - is_river)
        river_cells += int(is_river)
        masks["cliff"].append(round(cliff, 5))
        masks["alluvium"].append(round(max(0.0, min(1.0, alluvium)), 5))
        masks["river"].append(is_river)
        masks["ridge"].append(round(max(0.0, min(1.0, ridge)), 5))
        masks["sediment_fan"].append(round(max(0.0, min(1.0, fan)), 5))
    summary = {"river_cells": river_cells,
               "has_accumulation": accumulation is not None,
               "ridge_height_threshold_m": round(ridge_height, 4)}
    for key in ("slope_deg", "cliff", "alluvium", "ridge", "sediment_fan"):
        arr = masks[key]
        summary[key] = {"min": round(min(arr), 4), "max": round(max(arr), 4),
                        "mean": round(sum(arr) / len(arr), 4)}
    return masks, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report")
    parser.add_argument("--out", required=True)
    parser.add_argument("--cell-size", type=float, default=1.0)
    parser.add_argument("--river-threshold", type=int)
    parser.add_argument("--alluvium-accum-ref", type=float)
    parser.add_argument("--cliff-min-deg", type=float, default=32.0)
    parser.add_argument("--cliff-max-deg", type=float, default=55.0)
    parser.add_argument("--ridge-quantile", type=float, default=0.85)
    args = parser.parse_args(argv)
    if not (args.cell_size > 0 and math.isfinite(args.cell_size)):
        print("--cell-size must be positive and finite", file=sys.stderr)
        return 2
    if not (1.0 <= args.cliff_min_deg < args.cliff_max_deg <= 89.0):
        print("cliff degrees must satisfy 1 <= min < max <= 89", file=sys.stderr)
        return 2
    if not (0.0 <= args.ridge_quantile <= 1.0):
        print("--ridge-quantile must be in 0..=1", file=sys.stderr)
        return 2
    doc = json.loads(Path(args.report).read_text(encoding="utf-8"))
    width, height, heights, accumulation, report = unpack_report(doc)
    river_threshold = args.river_threshold
    if river_threshold is None:
        river_threshold = int(report.get("river_threshold", 16))
    if river_threshold < 1:
        print("--river-threshold must be >= 1", file=sys.stderr)
        return 2
    accum_ref = args.alluvium_accum_ref
    if accum_ref is None:
        accum_ref = float(max(4, river_threshold // 2))
    if not (accum_ref > 0 and math.isfinite(accum_ref)):
        print("--alluvium-accum-ref must be positive and finite", file=sys.stderr)
        return 2
    masks, summary = compute(width, height, heights, accumulation, args.cell_size,
                             river_threshold, accum_ref, args.cliff_min_deg,
                             args.cliff_max_deg, args.ridge_quantile)
    output = {
        "schema_version": 1,
        "source": {
            "width": width, "height": height,
            "filled_sha256": report.get("filled_sha256"),
            "used_filled_heights": "filled_heights" in report,
        },
        "cell_size_m": args.cell_size,
        "thresholds": {
            "river_threshold_cells": river_threshold,
            "alluvium_accum_ref_cells": accum_ref,
            "cliff_min_deg": args.cliff_min_deg,
            "cliff_max_deg": args.cliff_max_deg,
            "ridge_quantile": args.ridge_quantile,
        },
        "summary": summary,
        "masks": masks,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, indent=1) + "\n", encoding="utf-8")
    print("wrote %s (%dx%d, river_cells=%d, has_accumulation=%s)" % (
        out, width, height, summary["river_cells"], summary["has_accumulation"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
