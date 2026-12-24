#!/usr/bin/env python3
"""Render a geometry_uv_pack report JSON as a deterministic SVG atlas preview.

Usage: python uv_layout_svg.py <pack_report.json> <out.svg> [pixels_per_unit]

Accepts either the raw JSON-RPC tool result (`result.structuredContent.data`,
`result.content[0].text` JSON) or the bare report/data object. Standard library only.
"""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape


def load_report(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(doc, dict) and "result" in doc:
        result = doc["result"]
        if "structuredContent" in result:
            doc = result["structuredContent"]
    if isinstance(doc, dict) and "data" in doc and isinstance(doc["data"], (dict, str)):
        doc = doc["data"]
    if isinstance(doc, str):
        doc = json.loads(doc)
    required = ("atlas_width", "atlas_height", "placements")
    if not isinstance(doc, dict) or any(key not in doc for key in required):
        raise ValueError("not a geometry_uv_pack report")
    return doc


def render_svg(report, scale=256):
    width = float(report["atlas_width"])
    height = float(report["atlas_height"])
    w = max(1, int(round(width * scale)))
    h = max(1, int(round(height * scale)))
    pad = float(report.get("padding", 0.0))
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">',
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#20242b"/>',
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="none" '
        f'stroke="#8fb4ff" stroke-width="1"/>',
    ]
    colours = ("#4f8cff", "#57c785", "#f2b84b", "#e06c75", "#b48ead", "#56b6c2", "#d19a66")
    for slot, placement in enumerate(report["placements"]):
        x = float(placement["x"]) * scale
        y = float(placement["y"]) * scale
        pw = float(placement["width"]) * scale
        ph = float(placement["height"]) * scale
        colour = colours[int(placement.get("index", slot)) % len(colours)]
        lines.append(
            f'<rect x="{x:.3f}" y="{y:.3f}" width="{pw:.3f}" height="{ph:.3f}" '
            f'fill="{colour}" fill-opacity="0.72" stroke="#f8fafc" stroke-width="1"/>'
        )
        label = f"#{int(placement.get('index', slot))}"
        if placement.get("rotated"):
            label += " R"
        lines.append(
            f'<text x="{x + pw / 2:.3f}" y="{y + ph / 2:.3f}" fill="#0b1020" '
            f'font-family="monospace" font-size="12" text-anchor="middle" '
            f'dominant-baseline="middle">{escape(label)}</text>'
        )
    caption = (
        f"atlas {width:g} x {height:g} | islands {len(report['placements'])} | "
        f"padding {pad:g} | fill {float(report.get('occupied_area_ratio', 0.0)):.3f}"
    )
    lines.append(
        f'<text x="4" y="{h - 4}" fill="#e5e7eb" font-family="monospace" '
        f'font-size="10">{escape(caption)}</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main(argv):
    if len(argv) not in (3, 4):
        print(__doc__)
        return 2
    report = load_report(argv[1])
    scale = float(argv[3]) if len(argv) == 4 else 256.0
    svg = render_svg(report, scale)
    Path(argv[2]).write_text(svg, encoding="utf-8")
    print(f"wrote {argv[2]} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
