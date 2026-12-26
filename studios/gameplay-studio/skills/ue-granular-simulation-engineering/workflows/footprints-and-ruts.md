# Workflow: Footprints, Ruts and Granular Response

From "the ground should react" to a persistent, budgeted native deformation system.

## Phase 1 — Classify surfaces

1. Inventory ground materials in the level; map each to a granular class via `physics_material_validate` (or `ue-material-physics-engineering`): `displace` (dry sand/gravel), `compact` (snow, dry soil), `extrude` (wet mud), plus moisture/compaction state channels.
2. Record per-class parameters: max stamp depth, rim height, recovery rate, friction (dry/wet), compaction rate.

## Phase 2 — Choose deformation technique

3. Shallow visual tracks (boots, light vehicles): deformation RT + material WPO (technique 1).
4. Hero patches needing true mesh deformation: vertex animation (technique 2).
5. Persistent deep deformation (craters, heavy rut networks): batched Landscape heightfield edits (technique 3) + RT for the detail layer.
6. Contained volumes (snow drifts, sand piles): Geometry Script DynamicMesh (technique 4).

## Phase 3 — Build the stamp pipeline

7. Contact events: character foot IK events / vehicle wheel contact callbacks → queue stamps (position, radius, depth, class, load).
8. Stamp writer: flush queue to deformation RT per frame (cap writes/frame); accumulate depth with clamp; write rim/compaction/moisture channels.
9. Material: sample RT → WPO depth + gradient normals + roughness/AO (compaction) + darkening (moisture); blend with `ue-surface-imperfections`/`ue-material-layering` patterns.
10. Collision coupling: friction/rolling-resistance tables driven by moisture/compaction channels; deep cases rebuild landscape collision sections.

## Phase 4 — Effects and feedback

11. Niagara contact effects: snow puff, mud splatter, gravel pop (particle budgets via `physics_budget_estimate`); Niagara Fluids for wet splash bodies where needed.
12. Audio/haptics hooks from the same stamp events.
13. Vehicle/character tuning: verify suspension travel vs rut depth; adjust clamp if objects bottom out.

## Phase 5 — Persistence

14. Serialize per cell: deformation RT tiles (compressed), stamp event log (sparse), compaction/moisture state — via `ue-world-simulation-state` snapshot/delta.
15. Restore: RT blit + recent-stamp replay for smooth catch-up; never re-simulate history.

## Phase 6 — Verify

16. Visual: depth scales with load (vehicle > boot); wet mud rims; snow compacts then holds.
17. Physical: friction changes are felt (vehicle understeer on wet mud, slip on loose sand).
18. Memory: RT tiles within budget on 16 GB target (`physics_budget_estimate` memory term + actual RT sizes).
19. Performance: stamp flush + material cost within frame budget; `stat GPU`/Unreal Insights for material RT sampling cost.
20. Persistence round-trip: save → reload → deformation restored, no drift, no double-accumulation.