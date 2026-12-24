#!/usr/bin/env python3
"""Write a terrain_erosion_simulate / terrain_hydrology_analyze report as 16-bit PNG.

Usage:
  python heightmap_png.py <report.json> <out.png> [--normalize]
      [--min-height M --max-height M] [--map-out map.json] [--verify]

Standard library only. Accepts a raw report object, an MCP tool result wrapper
(`result.structuredContent.data` or `result.content[0].text`), or a saved
JSON-RPC response. Heights are metres; grid is row-major top-left origin.
"""
import argparse
import binascii
import json
import struct
import sys
import zlib
from pathlib import Path

PNG_SIG = b"\x89PNG\r\n\x1a\n"
ORIENTATION = "row-major top-left origin"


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
    if "heights" not in doc:
        raise ValueError("report has no 'heights' array (use erosion or hydrology report)")
    width, height = int(doc.get("width", 0)), int(doc.get("height", 0))
    heights = doc["heights"]
    if width < 2 or height < 2 or width > 257 or height > 257:
        raise ValueError("width/height must be in 2..=257")
    if len(heights) != width * height:
        raise ValueError("heights length does not match width * height")
    values = [float(v) for v in heights]
    if any(not (-1e308 < v < 1e308) for v in values):
        raise ValueError("non-finite height")
    return width, height, values


def quantize(values, min_h=None, max_h=None):
    if (min_h is None) != (max_h is None):
        raise ValueError("provide both --min-height and --max-height, or neither")
    mode = "normalize"
    if min_h is None:
        min_h, max_h = min(values), max(values)
    else:
        mode = "fixed"
        if not max_h > min_h:
            raise ValueError("--max-height must exceed --min-height")
    span = max_h - min_h
    clipped = 0
    pixels = []
    for value in values:
        if value < min_h or value > max_h:
            clipped += 1
        if span <= 0.0:
            pixel = 0
        else:
            pixel = int(round(((value - min_h) / span) * 65535.0))
            pixel = max(0, min(65535, pixel))
        pixels.append(pixel)
    mapping = {
        "bit_depth": 16,
        "color_type": "grayscale",
        "mode": mode,
        "min_height_m": min_h,
        "max_height_m": max_h,
        "height_span_m": span,
        "mapping": "(pixel / 65535) * height_span_m + min_height_m",
        "orientation": ORIENTATION,
        "clipped_cells": clipped,
        "quantization_step_m": (span / 65535.0) if span > 0 else 0.0,
    }
    return pixels, mapping


def chunk(tag, payload):
    crc = binascii.crc32(tag + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)


def encode_png(width, height, pixels):
    if len(pixels) != width * height:
        raise ValueError("pixel count mismatch")
    rows = bytearray()
    for y in range(height):
        rows.append(0)  # filter type 0 (None)
        row = pixels[y * width:(y + 1) * width]
        rows.extend(struct.pack(">%dH" % width, *row))
    ihdr = struct.pack(">IIBBBBB", width, height, 16, 0, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=9)
    return PNG_SIG + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def decode_png(data):
    if not data.startswith(PNG_SIG):
        raise ValueError("bad PNG signature")
    pos, width, height, idat = 8, None, None, bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        if crc != (binascii.crc32(tag + payload) & 0xFFFFFFFF):
            raise ValueError("PNG CRC mismatch")
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, color, comp, filt, interlace = struct.unpack(">IIBBBBB", payload)
            if (depth, color, comp, filt, interlace) != (16, 0, 0, 0, 0):
                raise ValueError("unexpected PNG header")
        elif tag == b"IDAT":
            idat.extend(payload)
        elif tag == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    stride = width * 2 + 1
    if len(raw) != height * stride:
        raise ValueError("unexpected raw PNG length")
    pixels = []
    for y in range(height):
        offset = y * stride
        if raw[offset] != 0:
            raise ValueError("only filter type 0 is supported")
        pixels.extend(struct.unpack(">%dH" % width, raw[offset + 1:offset + stride]))
    return width, height, pixels


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report")
    parser.add_argument("output")
    parser.add_argument("--normalize", action="store_true", help="map report min..max to 0..65535 (default)")
    parser.add_argument("--min-height", type=float)
    parser.add_argument("--max-height", type=float)
    parser.add_argument("--map-out")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)

    doc = json.loads(Path(args.report).read_text(encoding="utf-8"))
    width, height, values = unpack_report(doc)
    if args.normalize and (args.min_height is not None or args.max_height is not None):
        print("use either --normalize or --min-height/--max-height", file=sys.stderr)
        return 2
    pixels, mapping = quantize(values, args.min_height, args.max_height)
    png = encode_png(width, height, pixels)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(png)
    mapping.update({
        "width": width,
        "height": height,
        "source": str(Path(args.report).name),
        "png": out.name,
        "encoded_sha256": __import__("hashlib").sha256(png).hexdigest(),
    })
    if args.verify:
        w2, h2, p2 = decode_png(png)
        if (w2, h2) != (width, height) or p2 != pixels:
            print("verify failed: decoded PNG differs from quantized pixels", file=sys.stderr)
            return 1
        mapping["verified_roundtrip"] = True
    else:
        mapping["verified_roundtrip"] = False
    if args.map_out:
        Path(args.map_out).write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")
    print("wrote %s (%dx%d, %d bytes, mode=%s, clipped=%d, verified=%s)" % (
        out, width, height, len(png), mapping["mode"], mapping["clipped_cells"],
        mapping["verified_roundtrip"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
