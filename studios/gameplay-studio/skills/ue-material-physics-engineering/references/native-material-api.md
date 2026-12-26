# Native Material Physics API (UE 5.8.4)

Verified against local engine headers (read-only). No engine source copied.

## Physics material assets

| Asset/API | Module | Role |
| --- | --- | --- |
| `UPhysicalMaterial` | `Engine` (`Physics/PhysicalMaterial.h` area) | Friction (per-axis optional), restitution, combine rules, density; the classic surface physics asset |
| `UChaosPhysicalMaterial` | `PhysicsCore`/`Chaos` area | Chaos-native physical material: friction/restitution + mass/density overrides for Chaos bodies |
| `UCollisionResponse` | `Engine` | Per-channel response (block/overlap) — pair with physics materials |
| `UAssetUserData`/material interface | — | Material identity tagging for gameplay dispatch |

Verified 5.8 paths: `Engine/Classes/PhysicsEngine/PhysicsSettings.h`, `Engine/Classes/PhysicsEngine/BodyInstance.h` (mass/damping/auto-expand), `PhysicsCore` module (`D:\UE_5.8\Engine\Source\Runtime\PhysicsCore`).

## Damage and fracture hooks

| API | Where | Role |
| --- | --- | --- |
| `UGeometryCollectionComponent::DamageThreshold` (`TArray<float>`) | `GeometryCollectionEngine` | Per-piece fracture difficulty |
| `bUseSizeSpecificDamageThreshold` | same | Small pieces break easier automatically |
| `SetEnableDamageFromCollision(bool)` | same | Impact energy → strain |
| `ApplyInternalStrain(...)` | same | Accumulating/fatigue damage |
| `FGeometryCollectionDamagePropagationData` | same | Break/shock propagation factors |
| Breaking/collision event filters | `ChaosSolverEngine` | Energy/size/distance gating of break events |

## Dispatch pattern (C++)

```cpp
// Pseudocode — verified API names, original structure
void OnHit(UPrimitiveComponent* Comp, FHitResult& Hit)
{
    UPhysicalMaterial* PhysMat = Hit.PhysicalMaterial;   // verified member
    FName Class = ResolveMaterialClass(PhysMat);          // project mapping
    if (Class == TEXT("glass"))
    {
        GC->ApplyExternalStrain(Hit.ItemIndex /* or nearest */, Hit.Location,
                                Radius, /*PropagationDepth*/ 2,
                                /*PropagationFactor*/ 0.6f, /*Strain*/ 0.8f);
    }
    // wood: depth 1, higher strain, grain-aligned fracture asset
    // steel: no strain; route to deformation/tear system
}
```

`FHitResult::PhysicalMaterial`, `ItemIndex`, `Location`, `ImpactPoint`, impact velocity are the standard inputs (Engine `EngineClasses/Engine/EngineTypes.h` — `FHitResult` verified in ARC 01/02 passes).

## Vehicle/surface coupling

- Tire friction tables consume the same material table (`ue-vehicle-physics-engineering`); `UChaosVehicleWheel`/tuning friction curves keyed by surface class.
- Character movement: surface friction class from `FHitResult` → movement component friction/decay.

## Wet/temperature state

- No native "wetness" physics asset — implement as state channels (render target/actor state) that swap `UChaosPhysicalMaterial`/`UChaosPhysicalMaterial` references + friction tables atomically.
- Weather/environment systems (`ue-environment-realism` patterns) drive the state; this skill defines the physics consequences.

## Combine-rule guidance (validate pairs)

| Pair | Suggested rule | Rationale |
| --- | --- | --- |
| Character ↔ ground | Average friction | Predictable movement |
| Debris ↔ ground | Min friction | Small pieces slide/settle naturally |
| Vehicle ↔ ground | Dedicated tire curve | Suspension/tire model owns friction |
| Projectile ↔ destructible | Independent + impact energy | Damage from energy, not friction |

Document the chosen rule per collision channel in the project physics policy (see `ue-physics-collision` channel setup patterns).