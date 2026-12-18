"""Measure trusted synthetic checkpoint data with local, operator-selected codec DLLs."""

import argparse
import ctypes as c
import json
import random
import statistics
import time
import uuid
from pathlib import Path


def function(library, name, result, *arguments):
    operation = getattr(library, name)
    operation.restype = result
    operation.argtypes = arguments
    return operation


def run_codec(data, compress, decompress, capacity):
    encoded = c.create_string_buffer(capacity)
    decoded = c.create_string_buffer(len(data))
    encode_ms, decode_ms = [], []
    for _ in range(25):
        start = time.perf_counter_ns()
        size = compress(encoded, data)
        middle = time.perf_counter_ns()
        if not 0 < size <= capacity:
            raise RuntimeError("Compression failed")
        written = decompress(decoded, encoded, size)
        end = time.perf_counter_ns()
        if written != len(data) or decoded.raw != data:
            raise RuntimeError("Round trip failed")
        encode_ms.append((middle - start) / 1e6)
        decode_ms.append((end - middle) / 1e6)
    return {
        "bytes": size,
        "ratio": round(len(data) / size, 2),
        "encode_median_ms": round(statistics.median(encode_ms), 3),
        "decode_median_ms": round(statistics.median(decode_ms), 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zstd", type=Path, required=True)
    parser.add_argument("--lz4", type=Path, required=True)
    args = parser.parse_args()
    zstd, lz4 = (c.CDLL(str(p.resolve(strict=True))) for p in (args.zstd, args.lz4))
    ptr, size, integer = c.c_void_p, c.c_size_t, c.c_int
    zb = function(zstd, "ZSTD_compressBound", size, size)
    zc = function(zstd, "ZSTD_compress", size, ptr, size, ptr, size, integer)
    zd = function(zstd, "ZSTD_decompress", size, ptr, size, ptr, size)
    lb = function(lz4, "LZ4_compressBound", integer, integer)
    lc = function(lz4, "LZ4_compress_default", integer, ptr, ptr, integer, integer)
    ld = function(lz4, "LZ4_decompress_safe", integer, ptr, ptr, integer, integer)
    rng = random.Random(267)
    records = [
        dict(id=str(uuid.UUID(int=i + 1)), owner="vegetation", chunk=f"cell-{i // 64}",
             state=json.dumps({"damage": rng.randrange(100), "height_cm": rng.randrange(300)}))
        for i in range(8192)
    ]
    results = {}
    for count in (64, 8192):
        data = json.dumps(
            dict(version=1, world=str(uuid.UUID(int=1)), revision=1, records=records[:count]),
            separators=(",", ":"),
        ).encode()
        size = len(data)
        results[count] = {
            "input_bytes": size,
            "zstd_1": run_codec(data, lambda dst, src: zc(dst, zb(size), src, size, 1),
                                lambda dst, src, n: zd(dst, size, src, n), zb(size)),
            "zstd_3": run_codec(data, lambda dst, src: zc(dst, zb(size), src, size, 3),
                                lambda dst, src, n: zd(dst, size, src, n), zb(size)),
            "lz4_block": run_codec(data, lambda dst, src: lc(src, dst, size, lb(size)),
                                   lambda dst, src, n: ld(src, dst, n, size), lb(size)),
        }
    print(json.dumps({
        "zstd_version": function(zstd, "ZSTD_versionString", c.c_char_p)().decode(),
        "lz4_version": function(lz4, "LZ4_versionString", c.c_char_p)().decode(),
        "results": results,
    }, indent=2))


if __name__ == "__main__":
    main()
