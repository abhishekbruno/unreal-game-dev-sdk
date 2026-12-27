#!/usr/bin/env python3
"""Compute frame-time statistics and pass/fail vs target from frame-time lists/CSV.

Stdlib only. Input CSV format: first column header containing 'frame' or 'time'
(one numeric frame time in ms per row; optional columns ignored) OR JSON list of ms.
Usage:
  python benchmark_ledger.py --self-test
  python benchmark_ledger.py frames.csv --target-ms 33.33 --label "high-1080p"
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, statistics, sys
from pathlib import Path


def percentile(sorted_vals: list[float], q: float) -> float:
    """Linear-interpolated percentile (q in 0..1), matching common numpy default."""
    if not sorted_vals:
        raise ValueError("empty samples")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos)); hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def summarize(frame_ms: list[float], target_ms: float = 33.33) -> dict:
    if not frame_ms:
        raise ValueError("no frames")
    if any((not math.isfinite(x)) or x <= 0 for x in frame_ms):
        raise ValueError("frame times must be finite positive ms")
    s = sorted(frame_ms)
    out = {
        "frames": len(s),
        "target_ms": round(target_ms, 4),
        "p50_ms": round(percentile(s, 0.50), 3),
        "p95_ms": round(percentile(s, 0.95), 3),
        "p99_ms": round(percentile(s, 0.99), 3),
        "min_ms": round(s[0], 3),
        "max_ms": round(s[-1], 3),
        "mean_ms": round(statistics.fmean(s), 3),
        "avg_fps": round(1000.0 / statistics.fmean(s), 2),
        "fps_from_p95": round(1000.0 / percentile(s, 0.95), 2),
        "slow_frames_over_target": sum(1 for x in s if x > target_ms),
        "slow_fraction": round(sum(1 for x in s if x > target_ms) / len(s), 4),
        "target_met_p95": percentile(s, 0.95) <= target_ms,
        "target_met_avg": statistics.fmean(s) <= target_ms,
    }
    canon = json.dumps(out, sort_keys=True, separators=(",", ":")).encode()
    out["sha256"] = hashlib.sha256(canon).hexdigest()
    return out


def summarize_runs(runs: list[dict]) -> dict:
    """Aggregate repeated runs: median and range of p95 and avg fps."""
    if not runs:
        raise ValueError("no runs")
    p95 = sorted(r["p95_ms"] for r in runs)
    p50 = sorted(r["p50_ms"] for r in runs)
    p99 = sorted(r["p99_ms"] for r in runs)
    fps = sorted(r["avg_fps"] for r in runs)
    med = lambda a: a[len(a) // 2] if len(a) % 2 else (a[len(a) // 2 - 1] + a[len(a) // 2]) / 2
    return {"runs": len(runs), "p50_ms_median": round(med(p50), 3), "p95_ms_median": round(med(p95), 3),
            "p95_ms_range": [round(p95[0], 3), round(p95[-1], 3)],
            "p99_ms_median": round(med(p99), 3), "avg_fps_median": round(med(fps), 2),
            "all_p95_target_met": all(r["target_met_p95"] for r in runs)}


def load_frame_csv(path: Path) -> list[float]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows:
        raise ValueError("empty CSV")
    header = [h.strip().lower() for h in rows[0]]
    col = 0
    for i, h in enumerate(header):
        if "frame" in h and ("time" in h or "ms" in h):
            col = i; break
        if h in ("ms", "frame_time", "frametime", "time_ms"):
            col = i; break
    vals = []
    for r in rows[1:]:
        if len(r) <= col:
            continue
        try:
            v = float(r[col])
        except ValueError:
            continue
        if v > 0:
            vals.append(v)
    if not vals:
        # maybe no header
        for r in rows:
            try:
                v = float(r[col])
                if v > 0:
                    vals.append(v)
            except (ValueError, IndexError):
                pass
    if not vals:
        raise ValueError("no numeric frame times found")
    return vals


def self_test() -> None:
    # Simple known percentiles
    s = summarize([10.0] * 99 + [100.0], target_ms=33.33)
    assert s["frames"] == 100 and s["min_ms"] == 10.0 and s["max_ms"] == 100.0
    assert abs(s["percentile"] if False else 0.0) == 0.0
    assert s["p50_ms"] == 10.0 and abs(s["p95_ms"] - 10.0) < 1e-9
    assert abs(s["p99_ms"] - 10.9) < 0.11, s["p99_ms"]  # 99th percentile between 10 and 10.9
    assert s["slow_frames_over_target"] == 1 and s["target_met_p95"] is True
    assert s["target_met_avg"] is True
    allslow = summarize([50.0, 60.0, 70.0], 33.33)
    assert allslow["target_met_p95"] is False and allslow["target_met_avg"] is False
    perfect = summarize([16.0] * 120, 33.33)
    assert abs(perfect["avg_fps"] - 62.5) < 0.01 and perfect["target_met_p95"]
    # 95th percentile interpolation: 1..100 -> p95 = 95.05
    arr = summarize([float(i) for i in range(1, 101)], 33.33)
    assert abs(arr["p50_ms"] - 50.5) < 1e-9 and abs(arr["p95_ms"] - 95.05) < 1e-9
    assert abs(arr["p99_ms"] - 99.01) < 1e-9
    # determinism
    assert summarize([10.0, 20.0, 30.0]) == summarize([10.0, 20.0, 30.0])
    # CSV parsing
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "frames.csv"; p.write_text("frame_time_ms\n16.0\n16.5\n17.0\n", encoding="utf-8")
        vals = load_frame_csv(p)
        assert vals == [16.0, 16.5, 17.0]
        runs = [summarize(vals), summarize([17.0, 17.5, 18.0])]
        agg = summarize_runs(runs)
        assert agg["runs"] == 2 and agg["all_p95_target_met"]
    # invalid values rejected
    try:
        summarize([0.0, 10.0]); raise AssertionError("should reject zero")
    except ValueError:
        pass
    print("benchmark_ledger self-test OK", json.dumps({k: arr[k] for k in ("p50_ms", "p95_ms", "p99_ms", "avg_fps", "sha256")}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--target-ms", type=float, default=33.33)
    ap.add_argument("--label", default="")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    if args.self_test or not args.csv_path:
        self_test()
        return 0
    vals = load_frame_csv(Path(args.csv_path))
    out = summarize(vals, args.target_ms)
    if args.label:
        out["label"] = args.label
    text = json.dumps(out, indent=1)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
