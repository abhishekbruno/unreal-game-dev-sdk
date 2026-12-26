# Material Physics Principles

## What makes a material "read" correctly

Players identify materials by *failure behaviour* first, friction second, sound third. The physics table must therefore encode, per class:

1. **Failure mode** (how it breaks/deforms): shatter / crack / splinter / crush / deform / bounce / displace / compact / extrude.
2. **Surface interaction** (friction dry/wet, restitution): slipperiness and bounciness.
3. **Damage threshold** (how hard an impact before failure): specific fracture energy K_IC²/(2E) for brittle/fracturing classes; yield behaviour for ductile.
4. **State sensitivity** (wet, temperature, compaction): friction/strength shifts.

## Fracture mechanics essentials (gameplay level)

- **Brittle vs ductile:** brittle materials (glass, ice, stone, concrete in tension) fail with little plastic deformation — fast crack propagation, sharp fragments. Ductile materials (steel, wood in tension parallel, rubber) deform, neck/yield, then fail — bends before breaks.
- **Tensile vs compressive strength:** almost all quasi-brittle materials are much weaker in tension than compression (concrete ~10:1, glass ~20:1, stone ~10:1). This ratio drives *where* cracks start (tension side of a bending member) and the tension/compression ratio the kernel derives.
- **Fracture toughness K_IC:** resistance to crack propagation (MPa√m). Glass ~0.7–0.8, concrete ~1.0, steel 50–100+. Specific fracture energy G_c = K_IC²/E scales impact damage thresholds across classes: steel ~9000 J/m³ vs glass ~4 J/m³ — a ~2000x difference that *feels* right (glass shatters from a pebble; steel dents).
- **Grain/anisotropy:** wood is strong along grain, weak across; brick fails along mortar; slate splits in sheets. Encode as directional strength multipliers in fracture generation (`ue-fracture-engineering`).
- **Fragment size:** finer fracture ↔ higher strain rate / thinner sections / lower toughness. Thickness scales shard size (glass panes).

## Friction and restitution modelling

- **Static vs dynamic:** static breaks stiction, dynamic governs sliding; dynamic < static always (kernel enforces). Gameplay feel: static/dynamic gap ~1.2–1.5x for most surfaces.
- **Wet friction:** water film lubricates — friction drops 30–70% (mud 0.6→0.2 dry→wet; ice is the extreme: 0.1 dry, 0.05 wet). Porous materials (wood, soil, snow) absorb water → slower wetting, different drying.
- **Combine rules:** UE combines per-body friction/restitution by channel rule (average/multiply/etc.). Pair behaviour ≠ single-body values — validate pairs, document the rule per collision channel.
- **Restitution:** 0 = dead (mud, wet soil), 0.2–0.4 = most solids (wood, concrete, stone), 0.5–0.6 = lively (steel, glass), 0.7–0.9 = bouncy (rubber, superball). Restitution > 0.9 on heavy bodies = solver energy problems (kernel warns).

## Elasticity and damping (for deformables)

- Young's modulus E sets stiffness: rubber ~10 MPa, wood ~10 GPa, steel ~200 GPa. Wave speed sqrt(E/ρ) sanity-checks the pair (kernel warns outside 50–20000 m/s).
- Damping ratio ζ from material loss factor: metals low ζ (ring), polymers/wood medium, rubber high (dead bounce at high frequency, springy at low), fluids ~0.
- Plasticity: ductile materials keep deformation past yield — native solvers are elastic-first; use morph/dent systems or constraint rest-length drift (`ue-soft-body-deformation-engineering`).

## Temperature and phase state

- Water → ice: brittle switch (K_IC 0.12), friction collapse (0.05–0.1), fracture mode crack/shatter; volume expansion ~9% (cracking pressure on containers — fun gameplay detail).
- Snow → ice: compaction + refreeze raises strength, lowers friction slightly.
- Mud frozen: granular → brittle class switch.
- Model phases as state machines with atomic swaps (physics material + fracture class + friction tables + visual state in one tick).

## Table maintenance rules

1. The built-in table is the SDK's single source of truth; project tweaks fork it via validated profiles (`physics_material_validate`), never ad-hoc per-asset values.
2. Every consumer skill (fracture, destruction, vehicles, granular, fluids, soft body) reads the same table export.
3. Changes re-run validation (errors block, warnings need justification) and refresh the export timestamp in the project document.