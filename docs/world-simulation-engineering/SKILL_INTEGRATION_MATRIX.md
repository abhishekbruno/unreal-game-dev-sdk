# Skill integration

| Responsibility | Package | Maturity |
| --- | --- | --- |
| Data-oriented architecture, archetypes and sparse sets, scheduling, stable replay, Actor synchronization, LOD, large entity populations | Extend `ue-mass-entity` | L2 |
| World identity, structural damage, destroyed and spawned actors, stream-out and restore | Extend `ue-serialization-savegames`; reuse `ue-world-level-streaming` | L2 |
| Shared JSON contract, binary alternatives, DB selection, deltas, recovery, compression policy and storage template | Create `ue-world-simulation-state` | L2 skill with L4 offline SDK components |

The candidate names map into these existing responsibilities and the one cross-system package. No third-party skill files were imported.
