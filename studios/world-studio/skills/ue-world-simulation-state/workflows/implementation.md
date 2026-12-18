# Checkpoint workflow

1. Allocate stable UUIDs at authoring time for placed objects and first spawn for runtime objects. Assign a world scope, an owning adapter and a partition key before emitting any state.
2. At a fixed game-thread barrier, take bounded copies of dirty adapter state. Run workers on copies. Sort the resulting records by canonical UUID. Keep tombstones in each subsequent complete checkpoint until an explicit epoch migration can retire them.
3. Call `world_state_validate` with the UTF-8 JSON as `snapshot`. Capture the returned normalized document. Call `world_state_delta` with the previous and new documents as `base` and `target`.
4. Verify with `world_state_restore` using `base` and `delta`. Compare its returned JSON string with the normalized target. Publish the revision and its data in the same transaction.
5. Bind the checkpoint metadata to the validated document before calling the [SQLite template](../templates/sqlite_checkpoint.py). Use a dedicated SDK-authorized connection and configure durability for the target volume. Bind both metadata fields again after reading. The template stores one latest checkpoint per world, so keep separately verified older generations if recovery requires fallback.
6. Restore tombstones before actor exposure. Spawn approved runtime classes by UUID in an allocation pass, populate state in an apply pass, then resolve UUID references before adding entities to simulation or presentation.
7. If validation, storage or restoration fails, retain the previous committed revision and quarantine the rejected data. Preserve captured dirty state for a bounded retry.

Use the [snapshot fixture](../templates/snapshot-v1.json) and [structural schema](../schemas/snapshot-v1.schema.json) with the SDK validator. The schema covers interchange shape. The Rust validator enforces byte limits, sorted unique IDs, embedded JSON, and cross-document rules.
