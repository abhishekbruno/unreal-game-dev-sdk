---
name: ue-world-simulation-state
description: Design and validate bounded world checkpoints, incremental deltas, storage and crash recovery for Unreal simulations and offline workers.
---

Activate for cross-system world-state interchange, incremental save pipelines, compressed snapshots, database selection or recovery. For Unreal capture and reconstruction, also load `ue-serialization-savegames`. For entity processing, load `ue-mass-entity`.

Use a registered world UUID and one writer per stable entity UUID. Select an authorized workspace and a synthetic fixture before testing. Unreal SaveGame and World Partition supply the native starting point for project-local persistence. The SDK contract supports offline interchange and consistency checks.

1. Follow the [checkpoint workflow](workflows/implementation.md) to capture, validate and reconstruct a world revision.
2. Constrain producer and consumer memory before decoding. Split by independently committed partition when a checkpoint exceeds 4 MiB or 8,192 records. Exceeding either limit requires an explicit higher-level partition manifest before claiming a world-consistent restore.
3. Measure chunk size, serialization latency and queue growth on the target CPU. Keep compression and storage workers off the game thread. Start with one worker on a 16 GB machine and stagger background work with streaming.
4. Reject unsupported versions, bad IDs, stale deltas, digest mismatches, owner changes and unregistered adapter payloads. Verify tombstones before spawning runtime entities.
5. Verify round trips and injected failures using SDK component fixtures. Require an authorized disposable Unreal project to verify native adapters.

See the [source and license audit](references/upstream-provenance.md).

Use `simulation_clock_advance` to verify fixed-step tick schedules and catch-up debt. Use `simulation_replay_prepare` to bind ordered events to a verified checkpoint. Provide a world UUID, initial/through tick and exact checkpoint revision/digest. Consume the transcript in the adapter and compare simulation outcomes separately. The offline clock and event transcript are exact; Chaos and GPU behavior require independent live evidence and tolerances.

## Offline random streams and replay verification

Use simulation_random_sample for the versioned Philox stream, and simulation_replay_verify when an ordered transcript has per-tick counts and expected state digests. Verify Random123 known answers when changing the implementation. Replay applies supported StateDelta events to an offline checkpoint. Use native tolerances for Chaos and GPU outputs. See the [simulation kernel implementation report](../../../../docs/spatial-simulation-engineering/KERNEL_IMPLEMENTATION_REPORT.md) for provenance, measured constraints and offline validation.

## Advanced engineering fixtures

- runtime_exchange_stage — Validate and stage a checkpoint delta for a captured Unreal context. Data-only; requires an authorized owning-thread adapter to apply.

Use the existing operator-reviewed bridge for engine-owned operations. See the [architecture and evidence](../../../../docs/advanced-engineering/ARCHITECTURE_DECISION_RECORDS.md).


## Destruction State Persistence (ARC 03)

- Destruction-heavy worlds persist through this skill's snapshot/delta machinery: Geometry Collection rest transforms (`GetLocalRestTransforms`/`SetLocalRestTransforms`), broken/anchored sets, root state (`IsRootBroken`), deformation render-target tiles (granular ruts/footprints) and fluid-affecting state (wetness, flood level).
- Key state by `(component id, World Partition cell)`; delta-encode sparse event logs (stamp/break events) instead of full-state diffs.
- Never `ResetState()` on load; restore poses + anchors explicitly. Deterministic hero destruction prefers baked caches (Chaos Cache / NiagaraSimCaching) with seeds from the world simulation RNG.
- Coordination: `ue-chaos-destruction-engineering` (destruction runtime), `ue-granular-simulation-engineering` (surface deformation persistence), `ue-fluid-interaction-engineering` (fluid state), `ue-structural-failure-engineering` (persistent damage sequencing).

## ARC 04 environmental handoff

Persist only versioned regional weather, cell storage and sparse vegetation deltas. Keep transient particle and shader state derived. Use checkpoint and replay tools to compare seeded restores.
