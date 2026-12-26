# Provenance and Licenses — Vehicle Physics Engineering

## Native knowledge

- UE 5.8.4 headers verified read-only (`ChaosVehicleMovementComponent.h`, `ChaosVehicleWheel.h`, ChaosVehicles/ChaosModularVehicle plugin structure, PhysicsControl, Water buoyancy hooks). Unreal Engine EULA applies; **no engine source copied into this SDK**. API references are technical interoperability references; guidance is original.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA / status | Use |
| --- | --- | --- | --- |
| `jammyfu/open-game-skills` (vehicle-mount skill) | MIT (vendored upstream) | `upstream/general-game-skills/jammyfu__open-game-skills/` | Vehicle-mount integration patterns (gameplay-side, concept-level) |
| `gamedev-skills/awesome-gamedev-agent-skills` (physics-tuning) | MIT (vendored upstream) | `upstream/general-game-skills/gamedev-skills__awesome-gamedev-agent-skills/` | Physics tuning workflow patterns (concept-level) |
| `projectchrono/chrono` | BSD-3 | (metadata only) | Chrono vehicle models (concept mapping only; heavy engine, no adaptation) |
| Vehicle dynamics textbooks/curriculum | — | — | Load transfer, slip curves, suspension tuning concepts (general engineering knowledge, no copied text) |

**No upstream source or skill text copied.** Attribution recorded in `registry/skill-provenance.json`.

## Consult-only / rejected

- MuJoCo/Genesis/Newton: robotics/learning-oriented multiphysics — concept consultation only.
- Granular/sand vehicle research repos: no permissive, game-scale references found during ARC 03 discovery beyond the above.

## SDK-internal provenance

- No dedicated vehicle kernel capability. Justification (Stage 08): native Chaos Vehicles covers runtime; suspension stability reuses `physics_stability_check`; surface friction reuses `physics_material_validate`; scene sizing reuses `physics_budget_estimate`. A vehicle dynamics kernel would duplicate the native solver without a testable gameplay contract.
- Skill text: SDK-ORIGINAL.