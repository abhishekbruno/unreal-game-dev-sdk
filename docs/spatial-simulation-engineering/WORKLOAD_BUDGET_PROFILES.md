# Workload budget profiles

`simulation_workload_budget` exposes limits and lists every over-budget dimension. It reuses the rendering profile parser. HIGH maps to its QUALITY tier. The scheduler reserves deterministic work units and limits tasks using the selected profile. Other consumers can request and validate lower demand before invoking their independent hard ceilings.

| Profile | Entities | Queries | Tasks | Events | Replay/snapshot MiB each | Background work units | Update ceiling Hz |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ECO | 1,000 | 8 | 32 | 64 | 1 | 64 | 10 |
| BALANCED | 10,000 | 16 | 128 | 256 | 2 | 256 | 20 |
| HIGH | 25,000 | 32 | 256 | 512 | 3 | 512 | 30 |
| CINEMATIC | 50,000 | 64 | 512 | 1,024 | 4 | 1,024 | 60 |

Candidate limits are min(entities × queries, 1,000,000). Event byte allowances use 1 KiB per configured event. A separate measured allocator/RSS check remains necessary for deployment. Entity tiers are informed by 1k, 10k and 50k tests on the target CPU. HIGH is an interpolation. Frequencies, byte limits and work units are policy ceilings. No RTX 2050 performance certification is implied.
