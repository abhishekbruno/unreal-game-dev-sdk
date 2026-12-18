# Shared simulation architecture

Unreal adapters capture actor, Mass, vegetation, destruction, terrain and environment state at a fixed simulation barrier. Each writer owns its UUIDs and emits a complete normalized checkpoint or a forward delta relative to a known revision. Offline tools validate, compare and reconstruct using the Rust SDK. Storage publishes a checked revision transactionally. Adapter-defined payload contracts carry typed state and stable UUID references.

| Boundary | Contract |
| --- | --- |
| Identity | Non-nil canonical UUID scoped to a world. Gameplay assigns runtime UUIDs once. Engine handles and object paths are transient locators. |
| Ownership | One writer per UUID. The owning adapter remains fixed across revisions. A record can move cells. |
| Change event | Dirty updates or tombstones are collected against a specific revision. Sequence order is owned by the simulation barrier. |
| Snapshot | UTF-8 JSON v1, maximum 4 MiB and 8,192 records. Each adapter state is a JSON object encoded as a string up to 64 KiB, or null for a tombstone. |
| Delta | Changed and newly created records are complete upserts. Base and target digests identify normalized SDK documents. |
| Restore | Check scope, revision, both digests, adapter schemas and dependency references. Allocate IDs, apply data and resolve fixups in that order. |
| Publication | Compare-and-swap the expected durable revision. Keep prior verified generations where required. Invalid data leaves the current revision active. |

Weather, erosion, materials, ecosystems, damage, NPC behavior and offline workers can each define adapter-specific state contracts. Partition cohorts at the integration layer once a checkpoint reaches the component budget. An atomic partition manifest and native runtime capture are future integration work.

Use a bounded CPU worker queue on the i5-11400H system. Prioritize game-thread processing and peak working-set measurements during streaming. The RTX 2050 stays available for rendering. GPU compute and a distributed service are optional future system integrations.
