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
