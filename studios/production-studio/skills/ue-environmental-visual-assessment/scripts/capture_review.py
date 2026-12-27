#!/usr/bin/env python3
"""Validate an evidence manifest and run simple luminance/clipping stats on PPM images.

Stdlib only. Does not fabricate captures; failing/missing files are reported.
Usage:
  python capture_review.py manifest.json
  python capture_review.py --self-test
"""
from __future__ import annotations
import argparse, hashlib, json, sys, tempfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_ppm(path: Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    data = path.read_bytes()
    if not data.startswith(b"P6"):
        raise ValueError("only binary PPM P6 supported by this helper")
    # Parse header tokens (whitespace separated; ignore comments)
    idx = 2
    toks: list[bytes] = []
    while len(toks) < 3:
        while idx < len(data) and data[idx:idx + 1].isspace():
            idx += 1
        if data[idx:idx + 1] == b"#":
            while idx < len(data) and data[idx:idx + 1] != b"\n":
                idx += 1
            continue
        start = idx
        while idx < len(data) and not data[idx:idx + 1].isspace():
            idx += 1
        toks.append(data[start:idx])
    idx += 1  # single whitespace after maxval
    w, h, maxv = int(toks[0]), int(toks[1]), int(toks[2])
    if maxv != 255:
        raise ValueError("only 8-bit PPM supported")
    pixels = [(data[k], data[k + 1], data[k + 2]) for k in range(idx, idx + w * h * 3, 3)]
    if len(pixels) != w * h:
        raise ValueError("truncated PPM pixel data")
    return w, h, pixels


def image_stats(path: Path) -> dict:
    w, h, pixels = read_ppm(path)
    n = len(pixels)
    lum = [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in pixels]
    lum_sorted = sorted(lum)
    p = lambda q: lum_sorted[min(n - 1, int(q * (n - 1)))]
    clipped_hi = sum(1 for r, g, b in pixels if max(r, g, b) >= 250) / n
    clipped_lo = sum(1 for r, g, b in pixels if max(r, g, b) <= 2) / n
    # Global contrast proxy: share of pixels far from median (checks flat/black frames)
    med = p(0.5)
    contrast = sum(1 for v in lum if abs(v - med) > 24) / n
    return {"width": w, "height": h, "mean_luma": round(sum(lum) / n, 2), "p05": round(p(0.05), 2),
            "p50": round(med, 2), "p95": round(p(0.95), 2), "clipped_hi_fraction": round(clipped_hi, 4),
            "clipped_lo_fraction": round(clipped_lo, 4), "contrast_fraction": round(contrast, 4)}


def validate_manifest(manifest: dict, check_hashes: bool = True) -> dict:
    issues: list[str] = []
    required_top = ["schema_version", "fixture_id", "captures"]
    for k in required_top:
        if k not in manifest:
            issues.append(f"manifest missing {k}")
    captures = manifest.get("captures", [])
    if not isinstance(captures, list):
        issues.append("captures must be a list"); captures = []
    verified = 0
    for i, c in enumerate(captures):
        for k in ("id", "scenario", "file_path", "resolution", "tier"):
            if k not in c:
                issues.append(f"capture {i} missing {k}")
        fp = c.get("file_path")
        if not fp:
            continue
        path = Path(fp)
        if not path.is_file():
            issues.append(f"capture {c.get('id', i)} file missing: {fp}")
            continue
        verified += 1
        if check_hashes and c.get("sha256"):
            if sha256_file(path) != c["sha256"]:
                issues.append(f"capture {c.get('id', i)} sha256 mismatch")
    return {"captures_declared": len(captures), "captures_present": verified, "issues": issues,
            "status": "OK" if not issues and captures else ("EMPTY_NOT_VERIFIED" if not captures else "ISSUES")}


def _write_ppm(path: Path, w: int, h: int, fn) -> None:
    body = bytearray()
    for y in range(h):
        for x in range(w):
            body.extend(bytes(fn(x / max(1, w - 1), y / max(1, h - 1)))[:3])
    path.write_bytes(f"P6\n{w} {h}\n255\n".encode() + bytes(body))


def self_test() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        gradient = td / "gradient.ppm"; black = td / "black.ppm"; flat = td / "flat.ppm"
        _write_ppm(gradient, 16, 16, lambda u, v: (int(255 * u), int(255 * v), 128))
        _write_ppm(black, 16, 16, lambda u, v: (0, 0, 0))
        _write_ppm(flat, 16, 16, lambda u, v: (128, 128, 128))
        gs = image_stats(gradient)
        bs = image_stats(black)
        fs = image_stats(flat)
        assert gs["mean_luma"] > 60 and gs["contrast_fraction"] > 0.3, gs
        assert bs["clipped_lo_fraction"] == 1.0 and bs["contrast_fraction"] == 0.0
        assert fs["contrast_fraction"] == 0.0 and fs["mean_luma"] == 128
        # manifest validation: empty -> NOT_VERIFIED; bad hash -> issue; good -> OK
        r_empty = validate_manifest({"schema_version": "1.0", "fixture_id": "t", "captures": []})
        assert r_empty["status"] == "EMPTY_NOT_VERIFIED" and r_empty["captures_present"] == 0
        good = {"schema_version": "1.0", "fixture_id": "t", "captures": [
            {"id": "c1", "scenario": "s", "file_path": str(gradient), "resolution": "16x16", "tier": "Low",
             "sha256": sha256_file(gradient)}]}
        r_good = validate_manifest(good)
        assert r_good["status"] == "OK" and r_good["captures_present"] == 1, r_good
        bad = json.loads(json.dumps(good)); bad["captures"][0]["sha256"] = "0" * 64
        assert validate_manifest(bad)["status"] == "ISSUES"
        bad2 = json.loads(json.dumps(good)); bad2["captures"][0]["file_path"] = str(td / "missing.ppm")
        assert validate_manifest(bad2)["status"] == "ISSUES"
        print("capture_review self-test OK", json.dumps({"gradient": gs, "ok": r_good["status"]}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.manifest:
        self_test()
        return 0
    m = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    out = validate_manifest(m)
    for c in m.get("captures", []):
        p = Path(c.get("file_path", ""))
        if p.is_file() and p.suffix.lower() == ".ppm":
            out.setdefault("image_stats", {})[c.get("id", p.name)] = image_stats(p)
    print(json.dumps(out, indent=1))
    return 0 if out["status"] in ("OK", "EMPTY_NOT_VERIFIED") else 1


if __name__ == "__main__":
    sys.exit(main())
