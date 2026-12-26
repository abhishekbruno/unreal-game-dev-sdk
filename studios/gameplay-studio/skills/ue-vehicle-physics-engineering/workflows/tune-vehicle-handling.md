# Workflow: Tune Vehicle Handling and Surface Response

From chassis asset to a surface-aware, damage-aware, budgeted vehicle.

## Phase 1 — Baseline handling

1. Chassis: mass, CG height, wheelbase/track → static load distribution.
2. Suspension: ride frequency target (street 1–1.5 Hz, off-road 2–3 Hz), spring rates, compression/rebound damping, travel, anti-roll bars.
3. Tires: longitudinal + lateral slip curves (peak then falloff), load sensitivity.
4. Drivetrain: torque curve, gear ratios, brake balance, steering angle vs speed curve (`YawFromSteering` + speed-sensitive scaling).
5. Stability check: wheel-hop `ω = sqrt(k_wheel/m_corner)` via `physics_stability_check` at target timestep; soften springs or add substeps if `dt·ω` near 2.

## Phase 2 — Surface response

6. Map driveable surfaces to the material table (`ue-material-physics-engineering`): grip multiplier + rolling resistance per class.
7. Wire wheel contact → surface class (physics material / granular state) → curve multipliers.
8. Wet/ice state machines: swap tire curves atomically on moisture/temperature change.
9. Rut loop: wheel slip × load → deformation stamps (`ue-granular-simulation-engineering`); compaction → grip/rolling-resistance drift.

## Phase 3 — Damage and deformation

10. Impulse thresholds per panel/system; morph/dent deformation; Physics Control for dangling parts.
11. Performance degradation curves (power, steering, brakes) + catastrophic wreck swap (`ue-chaos-destruction-engineering`).
12. Vehicle-vs-environment: impact → strain on Geometry Collections.

## Phase 4 — Special media (optional)

13. Water: hull buoyancy + drag + propeller/rudder (see `ue-fluid-interaction-engineering`).
14. Air: drag/lift coefficients, angular damping, control-surface torque ∝ v².
15. Wind: global/local vectors + gust noise (seeded RNG).

## Phase 5 — Verify

16. Feel tests: accel/brake distance, slalom, handbrake turn, wet vs dry braking distance, ice slide, mud bog-down (rolling resistance + ruts visible).
17. Stability: no wheel hop on spawn/rough ground; no rollover at design speed; depenetration clean.
18. Budget: `physics_budget_estimate` with vehicle count; active-vehicle LOD/cull policy verified.
19. Replication: quantized state + intents; damage enums only (`ue-networking-replication`).
20. Record final tuning values + measured telemetry (distinguish from kernel estimates) in the vehicle document.