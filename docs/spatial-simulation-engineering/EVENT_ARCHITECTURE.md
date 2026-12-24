# Cross-system event architecture

Use a closed versioned envelope with world UUID, tick, phase ordinal, producer ID, producer-local sequence, event kind/version, causal reference and a validated payload. The compound identity `(world, tick, producer, sequence)` is stable across retries. Consumers apply after sorting by `(tick, phase, producer, sequence)`. Reject duplicates with conflicting payload bytes and treat byte-identical repeats as idempotent within the retained window.

| Kind | Example owner and consumers | Overload rule |
| --- | --- | --- |
| RainfallChanged, TemperatureChanged, SurfaceWetnessChanged | Weather → erosion or friction adapter, vegetation and NPC policy observers | Latest valid sample per source and zone only where consumers need current state |
| TerrainDeformed, VegetationDamaged, EntityDestroyed, StructureCollapsed | Authoritative world adapter → collision/navigation invalidation, persistence and presentation | Durable, never silently drop or coalesce distinct edits |
| SimulationZoneActivated, WorldChunkLoaded, WorldChunkUnloaded | Zone planner or World Partition adapter → workload eligibility and capture | Preserve lifecycle pairs and generation |

Validate event size, kind, world, scope and references before dispatch. A consumer emits changes and dependent events through a staged output. Bound the event and retry queues, quarantine invalid payloads, and apply an explicit backpressure signal. For durable consumers, publish the offset and resulting state with the same transaction; use idempotent effects across retries. For transient consumers, record failures without blocking the authoritative owner unless the event policy requires a barrier. Reject within-tick cycles or deliver the feedback event on the next tick with a hop limit.

Flecs stage/observer facilities and EnTT dispatcher behavior provide useful lifecycle comparisons. Unreal Mass signals, delegates and installed gameplay messaging can carry engine notifications. The recorded offline event envelope defines persistence and replay independently of engine delivery. [Pinned source review](REPOSITORY_DISCOVERY.md)
