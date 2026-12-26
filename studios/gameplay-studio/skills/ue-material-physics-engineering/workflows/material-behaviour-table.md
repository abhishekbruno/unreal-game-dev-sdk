# Workflow: Author and Wire the Material Physics Table

From art-directed material list to a validated, single-source-of-truth table wired into every physics system.

## Phase 1 — Inventory

1. List every surface material the game touches (floors, walls, props, terrain classes, vehicle surfaces, character contact surfaces).
2. Map each to the nearest built-in class (`physics_material_validate` table): pine_wood, oak_wood, glass, concrete, steel, ice, rubber, dry_soil, wet_mud, sand, snow, granite, brick.
3. Note art-direction deviations (e.g. "alien glass is bouncier than earth glass") — these become forked profiles.

## Phase 2 — Draft and validate

4. Fork built-in profiles for deviations; fill all fields (density, E, strengths, K_IC, friction dry/wet, restitution, Mohs, brittle/granular/porous flags).
5. `physics_material_validate` → resolve all errors; justify or fix warnings.
6. Export the validated table (JSON, `templates/material-physics-table.json` shape) as the project's single source of truth; record the export fingerprint.

## Phase 3 — Native wiring

7. Create `UChaosPhysicalMaterial`/`UPhysicalMaterial` assets per class; assign to mesh physics materials / collision.
8. Choose combine rules per collision channel (document in project physics policy; see `ue-physics-collision`).
9. Wire dispatch: hit result `PhysicalMaterial` → class → fracture mode / damage multiplier / audio-haptic class (pattern in `references/native-material-api.md`).
10. Set destruction damage thresholds from specific fracture energy ratios (relative, not absolute).

## Phase 4 — State modifiers

11. Wet: moisture channel (rain/contact with `ue-fluid-interaction-engineering`) → swap to wet friction values; porous materials wet/dry at class rates (`ue-granular-simulation-engineering`).
12. Temperature: freeze/melt state machines (water↔ice, mud↔frozen) with atomic swaps (physics material + fracture class + friction tables + visuals in one tick).
13. Compaction: vehicle/pedestrian traffic raises compaction → friction up, depth response down (granular skill).

## Phase 5 — Verify

14. Pair tests: boot on each surface (slip feel), ball drop per surface (bounce height ratio ≈ restitution), vehicle on dry vs wet (traction change), impact per surface (fracture mode matches class).
15. Cross-skill consistency: fracture patterns (`ue-fracture-engineering`), destruction thresholds (`ue-chaos-destruction-engineering`), vehicle curves (`ue-vehicle-physics-engineering`) all read the same export.
16. Re-validate after any table change; refresh fingerprint in the project document.