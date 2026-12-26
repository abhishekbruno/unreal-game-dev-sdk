# Workflow: Author Geometry Collection Destruction

End-to-end pipeline from intact structure to tuned, persistent, budget-safe Chaos destruction.

## Phase 0 — Offline planning (kernel, no editor)

1. Model the structure as a node/member graph (or fragment/bond graph for already-fractured assets).
2. `physics_structure_analyze` → find unsupported clusters, load paths, bridges (single points of failure), redundancy. Decide *where* failure should start and which members are critical.
3. `physics_fracture_propagate` with representative impacts → predicted broken bonds, dislodged fragment count, debris mass/size distribution.
4. `physics_budget_estimate` with the predicted fragment count at the target tier → fits/over + recommendations. Iterate fragment counts until the Medium tier fits with ≥ 15% headroom.
5. Record the chosen budgets in `templates/destruction-budget.json` and hand the numbers to the editor phase.

## Phase 1 — Asset authoring (editor, operator-approved)

6. Enable plugins: `GeometryCollectionPlugin`, `FieldSystemPlugin`, `ChaosSolverPlugin` (Experimental in 5.8).
7. Fracture Editor on the source mesh: cluster by material/thickness; target the fragment count from Phase 0; grade cell size by expected strain (finer at impact-prone zones).
8. Set connection strength per boundary; anchor foundation pieces; verify no floating pieces at rest (use the debug draw actor).
9. Assign `UChaosPhysicalMaterial` per material class; set `DamageThreshold` array + `bUseSizeSpecificDamageThreshold`.

## Phase 2 — Solver and events

10. Dedicated `AChaosSolverActor`: cap `PerAdvanceBreaksAllowed` (start 64/frame), set reschedule limit, enable `bGenerateBreakData` + breaking filter (impact energy threshold), collision filter only if gameplay reads collisions.
11. `SetAsCurrentWorldSolver()` or assign per-component `ChaosSolverActor`.
12. Add `UChaosEventListenerComponent` + dispatcher for hero events only; use sort methods to prioritize.

## Phase 3 — Runtime integration (C++)

13. Bind impact/damage events → `ApplyExternalStrain(ItemIndex, HitLocation, Radius, PropagationDepth=1..2, PropagationFactor=0.6..0.8, Strain)`.
14. Scripted collapses: `CrumbleCluster` / `RemoveAllAnchors` + re-anchor; scripted area effects: `FieldSystemComponent` radial force + strain, or `InitializationFields` for rest-state fields.
15. Debris lifecycle: per-level collision profiles (shards non-colliding beyond level N), sleep thresholds, pool/cull beyond budget (Mass Entity), shrink oldest rubble first.

## Phase 4 — Persistence

16. On save: capture `GetLocalRestTransforms(false)`, broken/anchored sets, root state (`IsRootBroken`).
17. On load: `SetLocalRestTransforms(saved, true)` + re-apply anchors; never `ResetState()` on loaded worlds.
18. Store through `ue-world-simulation-state` snapshot/delta machinery; key by Geometry Collection component ID + World Partition cell.

## Phase 5 — Verification

19. `stat physics` + Chaos Insights on target hardware: solver ms, break events/frame, active fragment count vs Phase 0 budget.
20. Replay representative impacts; confirm cascade matches `physics_fracture_propagate` predictions qualitatively (counts within ~2x; exact match is not expected).
21. Save/load round-trip: destruction state restored, no rest-pose drift.