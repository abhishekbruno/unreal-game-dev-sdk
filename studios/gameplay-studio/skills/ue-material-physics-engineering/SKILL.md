---
name: ue-material-physics-engineering
description: "Author material-dependent physics in Unreal Engine 5.8: physics materials (friction/restitution), material strength and hardness tables, brittle vs ductile response, wet/temperature modifiers, impact damage thresholds and per-material fracture/damage behaviour, validated offline against an engineering reference table."
---

# UE Material Physics Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **Role:** Material-physics specialist: make every surface *feel* like its material — wood splinters, glass shatters, concrete crushes, steel bends, rubber bounces, wet things slip — through physics materials, damage thresholds and fracture classes, with values validated offline before wiring into assets.
- **Associated Capability IDs:** `physics-material-validate` (executable Rust kernel: reference table + validation), coordination with `ue-fracture-engineering` (fracture patterns), `ue-chaos-destruction-engineering` (damage thresholds), `ue-soft-body-deformation-engineering` (elasticity), `ue-granular-simulation-engineering` (wet/compaction), `ue-vehicle-physics-engineering` (tire/surface friction)
- **Execution Route:** `RUST_NATIVE` for offline validation; `UNREAL_CPP`/Editor for native physics material authoring.
- **Primary MCP Tools:** `physics_material_validate`
- **Offline Maturity:** L2 knowledge + L3 executable kernel + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** every physics skill consumes this one's output table; it is the single source of truth for material classes in the SDK.

## When To Activate

Activate for physics materials, friction coefficients, restitution/bounciness, material hardness/strength, brittle vs ductile, splinter vs shatter vs crush, impact damage, wet friction, temperature effects (ice/freeze), material response tables, or "make wood/glass/concrete/metal/rubber behave differently".

## The SDK material class model

One table drives all skills (built into `physics_material_validate`, 13 profiles):

`pine_wood`, `oak_wood`, `glass`, `concrete`, `steel`, `ice`, `rubber`, `dry_soil`, `wet_mud`, `sand`, `snow`, `granite`, `brick`

Each profile carries: density, Young's modulus, compressive/tensile/shear strength, fracture toughness K_IC, dry/wet static + dynamic friction, restitution, Mohs hardness, brittle flag, granular flag, porous flag. Values are **order-of-magnitude gameplay-tuning approximations**, not structural design values — documented as such everywhere they appear.

Derived per material (kernel output):

- **Fracture mode:** `shatter` (glass, ice-ish), `crack` (ice, granite-ish), `splinter` (wood), `crush` (compression-dominated), `deform` (steel, rubber-soft), `bounce` (rubber), `displace`/`compact`/`extrude` (granular).
- **Specific fracture energy** `K_IC²/(2E)` (J/m³, plane stress) — relative impact-damage threshold: steel ≫ concrete > glass.
- **Wave speed** `sqrt(E/ρ)` — plausibility check + audio/impact cue timing intuition.
- **Tension/compression ratio** and **wet/dry friction ratio** — consistency + behaviour cues.

## Validation workflow (offline, before wiring)

1. Draft material profiles (start from the built-in table; tweak per art direction).
2. `physics_material_validate` → errors (ranges: density (0, 25000), E (0, 1e12), strengths [0, 1e10), friction [0, 2], restitution [0, 1], Mohs [0, 10]) and warnings (dynamic > static, wet > dry, implausible wave speed, brittle-with-high-tension).
3. Fix errors; justify warnings (some are intentional: e.g. ice wet/dry equal).
4. Export the validated table as the project's single material-physics source of truth (JSON template in `templates/`).

## Native UE 5.8.4 physics material surface

| Concept | Native asset/API | Notes |
| --- | --- | --- |
| Friction/restitution | `UPhysicalMaterial` (Engine) + `UChaosPhysicalMaterial` | Friction combine order (Max/Average/Min/Multiply/Independent), restitution combine; per-axis friction possible |
| Friction/restitution pairs | `UCollisionResponse` + physics material on both bodies | Combine rule decides pair behaviour — validate pairs, not just singles |
| Damage thresholds | `UGeometryCollectionComponent::DamageThreshold[]`, `bUseSizeSpecificDamageThreshold` | Per-piece fracture difficulty (see `ue-chaos-destruction-engineering`) |
| Per-level/per-piece profiles | `SetPerLevelCollisionProfileNames`, `SetPerParticleCollisionProfileName` | Shards vs chunks vs root |
| Impact events → strain | `SetEnableDamageFromCollision` + event filters | Converts impact energy to strain; threshold tuning per material |
| Surface queries | `UPrimitiveComponent`/trace channel responses | Material identity from hit result (`FHitResult::PhysicalMaterial`) drives gameplay branching |
| Vehicle/surface | tire/friction tables (`ue-vehicle-physics-engineering`) | Consume the same table's friction values |

**Verified pattern:** hit results carry `PhysicalMaterial` — route on it to select fracture mode (fragile/ductile), damage multiplier, audio/haptic class and wet-state transition. This is the single dispatch point most material-physics gameplay hangs off.

## Wet and temperature modifiers

- **Wet:** friction drops toward the profile's wet values (mud 0.2, ice 0.05); porous materials absorb (moisture channel rises, drying rate per `ue-granular-simulation-engineering`); restitution often drops (water film); visual darkening via absorption (rendering skills).
- **Temperature:** freeze → water becomes ice class (brittle, K_IC 0.12, friction 0.05–0.1); melt → back to water/moisture. Model as a state machine keyed on zone temperature (`ue-environment-realism`/weather systems), swapping physics material + fracture class live.
- **State transitions must be atomic:** swap physics material + fracture class + friction tables in one tick to avoid mixed-state frames.

## Impact damage model (gameplay)

1. Impact energy ≈ ½mv² (or impulse from solver) × material coupling.
2. Damage = energy / specific_fracture_energy (kernel-derived) → normalized damage 0..1+.
3. Damage ≥ 1 → fracture event: route to `ue-fracture-engineering` pattern for the material class; partial damage → internal strain accumulation (`ApplyInternalStrain`) + visual chipping.
4. Ductile materials (steel): damage → deformation first (`ue-soft-body-deformation-engineering`), fracture last (tear cuts).
5. Granular materials: no fracture — displacement/compaction instead (`ue-granular-simulation-engineering`).

## Failure Diagnosis

- Everything bounces the same: restitution combine rule wrong, or physics material not assigned on one body; check pair combine order.
- Wet surfaces don't slip: wet friction values not wired (state machine swaps material but friction table unchanged).
- Glass behaves like concrete: fracture mode dispatch missing — hit result `PhysicalMaterial` not routed to fracture pattern.
- Validate warnings ignored → jitter/explosions: restitution > 0.9 on heavy bodies, or friction > 2 (solver limits).
- Material table drifts between skills: re-export from `physics_material_validate` and refresh all consumers (single source of truth rule).
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)

## ARC 04.2 specialist handoff

- Soil/mud/snow/wetness state feeding material friction/softness profiles is produced by `ue-soil-and-ground-interaction`, `ue-snow-ice-cryosphere` and `ue-surface-water-and-capillarity`; consume one shared snapshot with hysteresis instead of independent per-system wetness.
- Couple with `ue-vehicle-physics-engineering` for traction verification and `ue-environmental-visual-assessment` for visual wetness/snow consistency.
