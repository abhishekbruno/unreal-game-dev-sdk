# ECS selection

| Implementation | Data and execution model | Disposition |
| --- | --- | --- |
| Native Unreal Mass and MassSample | Archetype chunks expose contiguous fragment arrays to processor queries. MassSample demonstrates movement, observers, octree membership and instanced representation. | Default for native actors and crowds. Use MassSample as engineering reference. |
| Unreal-Flecs | Flecs world subsystem and Unreal-facing component and module bindings. The archived plugin descriptor marks the integration beta and experimental. | Reference for subsystem ownership and lifecycle adaptation. |
| Flecs | Archetypes with queries, observers and pipeline stages. Worker stages queue structural changes and merge at stage boundaries. | Reference for staged execution and an eventual engine-independent benchmark. |
| EnTT | Per-component sparse lookup, packed component storage and views or groups. Query cost depends on pool membership and component access patterns. | Reference for sparse component composition and compact isolated tools. |

Store hot simulation fields as small fragments and keep cold references separate. Chunk iteration improves locality for uniform queries. Sparse sets avoid duplicating whole archetype combinations, and sparse joins trade that benefit against access patterns. Defer entity creation, destruction and composition changes to a controlled barrier.

Epic documents archetype chunks, entity queries, traits and deferred changes through the Mass command buffer. [MassEntity overview](https://dev.epicgames.com/documentation/unreal-engine/overview-of-mass-entity-in-unreal-engine)

Use a stable tick and sorted UUID order for externally visible writes. Fix seed ownership and reduction order before comparing replay hashes. Introduce representation LOD and spatial partitioning separately from authority. Synchronize Actors at a game-thread barrier and specify which side owns each fact. Validate actor promotion and demotion during streaming.

Compare equal queries at 1k, 10k and 50k entities with representative tag churn. Record processor and structural flush time, memory, representation cost and frame-time percentiles. Mass is selected for native compatibility and existing integration. Comparative ECS performance remains unmeasured.
