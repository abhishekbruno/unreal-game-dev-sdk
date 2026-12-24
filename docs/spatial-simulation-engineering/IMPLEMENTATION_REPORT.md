# First-wave implementation report

The subsequent [simulation kernel delivery](KERNEL_IMPLEMENTATION_REPORT.md) extends this recorded baseline.

## Acquisition and security

Both approved GitHub repositories were verified through repository identity and exact commit metadata. The downloaded ZIPs matched the commit in the ZIP comment and the repository/revision in the root directory. The SDK archive auditor checked CRCs, entry and expansion limits, path traversal, Windows reserved names and member types. Root license bytes matched the independently fetched pinned license files. The source trees are in the ignored vault. No upstream source or binary was added to the SDK.

| Repository | Pinned revision | Bytes | ZIP SHA-256 | License |
| --- | --- | ---: | --- | --- |
| Random123 | [9545ff6413f258be2f04c1d319d99aaef7521150](https://github.com/DEShawResearch/random123/tree/9545ff6413f258be2f04c1d319d99aaef7521150) | 430,644 | `1e0c81eefb564710aa25025cee39ca2c44ace4bfb2893e2465c0029fa71e01f0` | BSD-3-Clause |
| RecastNavigation | [9f4ce64458dfae86e1239c525ddc219c4e9e06f1](https://github.com/recastnavigation/recastnavigation/tree/9f4ce64458dfae86e1239c525ddc219c4e9e06f1) | 2,805,710 | `27e297810ced58f13723771f0b7768339d93561e202762a4b713e849ceca90e4` | Zlib |

## SDK surface

| MCP tool | Input | Output |
| --- | --- | --- |
| `spatial_query_batch` | `batch`, a JSON string with version, world UUID, frame, generation, cell edge, limits, mutation and query arrays | Ordered hits and the input world/frame/generation |
| `simulation_clock_advance` | Initial tick, rate in Hz, max steps per frame and `frames`, a JSON string containing elapsed nanoseconds per frame | Tick, emitted steps, debt and fractional accumulator for each frame |
| `simulation_replay_prepare` | Base checkpoint and V1 replay request, each a JSON string | A canonical transcript string and SHA-256 of its exact UTF-8 bytes |

The Rust `PointGrid` API exposes insert, update, remove, radius, inclusive AABB region and radius-bounded nearest queries. Coordinates are signed integer centimetres in a single frame, from −2^40 to +2^40. The adapter conversion checks finiteness and rounds to whole centimetres, with half ties away from zero. Empty and duplicate-position results are deterministic. Radius/nearest results sort by squared distance then UUID, and regions sort by UUID. The wire serializes squared distance as a decimal string.

A minimal value for `batch`, before encoding it as a string.

```json
{
  "version": 1,
  "world": "86e40c6c-f264-4024-9cb5-38b874f0ff89",
  "frame": "fixture",
  "generation": 1,
  "cell_edge_cm": 128,
  "entity_limit": 16,
  "memory_budget_bytes": 8192,
  "mutations": [
    {"kind": "insert", "id": "9aa01199-f368-4e94-9f10-0ef0e073e1d2", "point": [-4, 0, 0]}
  ],
  "queries": [
    {"kind": "radius", "center": [0, 0, 0], "radius": 4},
    {"kind": "region", "min": [-4, 0, 0], "max": [0, 0, 0]}
  ]
}
```

The grid uses ordered cells and an ID reverse map, with an exhaustive scan fallback for large cell boxes. A request has up to 50,000 live entities, 100,000 commands, 64 queries, one million candidate checks and 8,192 cumulative hits. A cell query visits at most 4,096 cells before fallback. Applicable requests fail instead of returning incomplete results. The index and result scratch use a documented memory credit of up to 32 MiB. This is logical memory accounting, not a process RSS or allocator-metadata ceiling. MCP document byte limits apply after transport framing. The tools are stateless and expose no filesystem or Unreal mutation arguments.

`replay::FixedClock` uses integer nanoseconds and an exact rational accumulator. A replay request validates the initial checkpoint hash, world and revision, sorts by tick, phase, producer, and sequence, and rejects repeated event identities. The digest binds the prepared input transcript. It does not validate simulation outcomes or replay external effects. Event payloads are structurally checked JSON objects and remain owned by each adapter. SDK parent-zone admission, durable journals, concurrent writers and live engine bindings remain outside this increment.

Replay v1 requires `version`, `world`, `seed`, `initial_tick`, `through_tick`, `rate_hz`, `max_steps`, `base_revision`, `base_sha256` and `events`. Each event has `tick`, `phase`, `producer` UUID, `sequence`, `kind` and `payload` as object JSON text. The initial tick is exclusive and the final tick is inclusive. The clock accepts at most 10,000 Hz, 256 steps per frame and one million pending ticks. Use zero elapsed nanoseconds to drain debt. The transcript seed and tick fields are limited to integers representable exactly in common JSON clients.

`counter_address` and `CounterRandom` define a Philox4x32-shaped interface using a versioned SHA-256 key derivation and separate tick and draw lanes. This increment has no Philox implementation. A later backend needs pinned rounds and known-answer validation. The derived key has 64 bits, so collision freedom between distinct streams is not guaranteed. [Random123 Philox header](https://github.com/DEShawResearch/random123/blob/9545ff6413f258be2f04c1d319d99aaef7521150/include/Random123/philox.h) · [Known-answer vectors](https://github.com/DEShawResearch/random123/blob/9545ff6413f258be2f04c1d319d99aaef7521150/tests/kat_vectors)

Exact determinism applies to offline integer geometry, clock arithmetic and transcript input ordering under the V1 contracts. Native navigation, Unreal Chaos, floating-point simulation and GPU outputs require build-specific instrumentation, tolerance policies and separate authorization.

## Implementation locations

- Spatial engine and randomized oracle tests in `crates/sdk-core/src/spatial.rs` and `crates/sdk-core/tests/spatial.rs`.
- Clock, replay preparation and counter interface in `crates/sdk-core/src/replay.rs`, with checkpoint identity in `crates/sdk-core/src/world_state.rs`.
- Handler registration in `crates/sdk-mcp/src/lib.rs`; router discovery in `crates/sdk-capabilities/src/lib.rs`; protocol tests in `crates/sdk-cli/tests/integration_tests.rs`.
- Release benchmark harness in `crates/sdk-core/examples/spatial_bench.rs`. [Measured benchmark](SPATIAL_BENCHMARK.md)
- Existing Mass, navigation and world-state skill packages were extended. No new skills, crates or required dependencies were added.

## Verification

| Check | Result |
| --- | --- |
| Cargo format, check and Clippy | `cargo fmt --check`, `cargo check --workspace` and `cargo clippy --workspace --all-targets` passed. |
| Rust workspace | 46 tests passed. This includes 12,000 randomized spatial mutation trials and 36,000 radius, region and nearest comparisons against an exhaustive oracle. |
| MCP stdio | Exercised all three handlers, transcript digest verification, spatial path-argument rejection and targeted skill routing. |
| SDK Python regression suite | 45 tests passed. |
| Skills and capability registries | V2 validation passed with 173 skills, 263 capabilities and 50 native Rust entries. Strict Antigravity validation passed for the legacy bundles and the staged V2 gameplay/world packages. Detailed navigation and Mass examples were moved to linked references to fit the skill loader's 24 KB limit. |
| Release benchmark | Nine distribution/population combinations measured against exhaustive scanning. [Measured benchmark](SPATIAL_BENCHMARK.md) |
| Resource inventory | 69 local archives, with 67 recorded unique hashes. Only the two approved new archives were acquired. |

Additional expenditure was ₹0. Project Ironvale and live gameplay certification were outside the executed scope.
