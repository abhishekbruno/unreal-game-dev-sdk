# Compression benchmark

Measured on Windows with an Intel Core i5-11400H. The workload was a deterministic set of 64 or 8,192 synthetic vegetation records. The script verified each round trip and reported median CPU-call time over 25 trials. These are memory-to-memory measurements without disk I/O, frame containers, dictionaries, threading or Unreal overhead.

| Records | Input bytes | Codec | Output bytes | Ratio | Encode median ms | Decode median ms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 64 | 8,434 | LZ4 block | 1,042 | 8.09 | 0.005 | 0.002 |
| 64 | 8,434 | Zstandard 1 | 579 | 14.57 | 0.019 | 0.011 |
| 64 | 8,434 | Zstandard 3 | 613 | 13.76 | 0.017 | 0.008 |
| 8,192 | 1,078,800 | LZ4 block | 135,008 | 7.99 | 0.645 | 0.306 |
| 8,192 | 1,078,800 | Zstandard 1 | 63,849 | 16.90 | 1.446 | 0.763 |
| 8,192 | 1,078,800 | Zstandard 3 | 77,063 | 14.00 | 2.751 | 0.782 |

LZ4 is the first interactive candidate on this workload. Zstandard level 1 is the first archive and transfer candidate. Level 3 produced larger output on both fixtures. Choose levels from representative damage, terrain and snapshot records. Test trained dictionaries only with a stable dictionary ID and verified reader distribution. For large worlds, benchmark independent chunks, bounded streaming windows, I/O throughput, p95 latency and peak working set before enabling parallel compression.

The SDK MCP wire contract uses uncompressed JSON. The optional SQLite template uses bounded zlib from Python's standard library. Compare project-enabled Unreal codecs separately. Epic documents Oodle Data primarily in package compression workflows. [Oodle Data documentation](https://dev.epicgames.com/documentation/unreal-engine/oodle-data?lang=en-US)

Reproduce using [the benchmark script](../../scripts/benchmark_world_compression.py), Zstandard 1.5.7 and a local LZ4 1.12.0 DLL. The latter was built from the audited archive's `lib/lz4.c` with GCC `-O3 -shared`. The benchmark expects trusted DLLs chosen explicitly by the operator.
