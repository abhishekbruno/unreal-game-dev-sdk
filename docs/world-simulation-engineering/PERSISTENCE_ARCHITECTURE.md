# Native world persistence

Start with explicit SaveGame state and a subsystem that observes world and level lifecycle events. Track persistent identity independently from object lifetime. World Partition controls residency. Persisted state determines changes to restore when a cell becomes active. SPUD's subsystem tracks deletions and actor lifecycles as a design reference.

Evaluate the engine's Level Streaming Persistence plugin for configured properties on placed Actors. Use explicit save orchestration for durable application reload and spawned entities. [Epic's actor and Mass persistence tutorial](https://dev.epicgames.com/community/learning/tutorials/1mj4/unreal-engine-persisting-world-state-with-actors-instanced-actors-and-mass) [SaveGame documentation](https://dev.epicgames.com/documentation/en-us/unreal-engine/saving-and-loading-your-game-in-unreal-engine)

| Scenario | Adapter state |
| --- | --- |
| Destroyed building or collected resource | Stable ID and tombstone applied before exposure |
| Opened door | Desired open state and lock state restored after initial component registration |
| Damaged vegetation | Damage inputs, stable instance identity and derived representation |
| Runtime-generated object | Spawn recipe selected from a class/asset allowlist, UUID, transform and state |
| Environmental conditions | Owning regional adapter, revision and sampled state |
| Deformed terrain | Versioned edits against a matching base terrain revision, applied before collision rebuild |

Capture dirty state before unload. Persist in an authorized destination. Restoring worlds requires native C++ adapter tests for streaming transitions, reference fixups, duplication, package reload and class compatibility.
