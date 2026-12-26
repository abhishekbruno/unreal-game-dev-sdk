# Workflow: Generate Material-Aware Fracture

From intact mesh to budget-safe, material-believable fragment set.

## Phase 1 — Classify the material

1. Identify the material class; look it up (or author a profile) with `physics_material_validate`.
2. Record: kernel fracture class (`shatter`/`crack`/`splinter`/`crush`/`deform`/`displace`), K_IC, tensile/compression ratio, porosity, grain direction (wood/brick).
3. `deform`/`bounce` classes → stop; route to `ue-soft-body-deformation-engineering` (fracture is the wrong tool).

## Phase 2 — Budget the fragments

4. Estimate the disturbed volume (impact zone radius from expected damage events).
5. `physics_budget_estimate` → active fragment cap at target tier.
6. Allocate: impact zone ~60% of budget (fine cells), mid zone ~30% (medium cells), far zone ~10% (coarse cells or dormant intact pieces).

## Phase 3 — Generate (native)

7. Choose the primary pattern:
   - isotropic fine (glass, ice): Voronoi, seed density graded by distance to impact;
   - anisotropic (wood, brick): stretched Voronoi metric along grain/courses, or Planar Cut splits;
   - chunky irregular (concrete, stone): jittered + relaxed Voronoi, reject slivers;
   - tear lines (steel/metal): Geometry Script cuts at stress points, minimal fragmentation.
8. Fracture Editor / Geometry Dataflow clustering nodes → `UGeometryCollection` rest collection; or offline batch generation for hero assets.
9. Set connection strength per boundary from material class (weaker across grain, stronger along rebar/mortar exceptions).
10. Anchor support contacts; verify no rest-state overlaps (depenetration check).

## Phase 4 — Validate offline

11. Build the fragment/bond graph from the generated pieces (positions, masses from volume × density, radii from bounding spheres, strengths from material).
12. `physics_fracture_propagate` with 2–3 representative impacts → broken bonds, dislodged count/mass, size histogram, cascade depth.
13. Compare histogram to intent (many small near impact, few large far); iterate seed density/anisotropy — not raw counts.
14. `physics_budget_estimate` with predicted active count → fits at tier with ≥ 15% headroom?

## Phase 5 — Native consumption

15. Per-level collision profiles: shards beyond level 2 stop colliding (`SetPerLevelCollisionProfileNames`).
16. Damage thresholds: size-specific (small pieces break easier); material-driven (`ue-material-physics-engineering`).
17. Dormant activation: intact far-zone pieces swap to fractured state only when strain reaches them (event filter + `CrumbleCluster` or field trigger).
18. Bake hero fractures with Chaos Cache where determinism/cost demands.

## Phase 6 — Verify

19. Visual check: fracture silhouette matches the material recipe (glass radial, wood grain-split, concrete chunky).
20. Solver check: `stat physics` during break; fragment count within budget; no rest-state jitter.
21. Record the final recipe (seed density, anisotropy, cell size range, budget) in the project's destruction document.