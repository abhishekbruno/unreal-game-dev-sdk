---
name: ue-niagara-environmental-fx
description: "Author GPU-budgeted UE 5.8 Niagara environmental FX (drifting dust motes, steam vents, ambient sparks, light-shaft particulates, and rain/mist) verified against NiagaraComponent.h."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation using official UE 5.8 `NiagaraComponent.h` & `NiagaraSystem` (`MIT License`)
- **Associated Capability IDs:** `niagara-environmental-particles`
- **Supported Execution Route:** `BRIDGE_MCP_GUARDED_MUTATION + KNOWLEDGE_ONLY` (MCP `NiagaraToolsets` + Niagara Python/C++)
- **Primary CLI / MCP Entry:** `uesdk performance analyze`

## Activation Conditions

Activate when adding subtle environmental atmosphere particles (sunbeam dust motes, localized turbine steam plumes, dripping rain sheets, ambient electrical arcs) in UE 5.8+.

## Technical Knowledge & Implementation Workflow

1. Confirm `Niagara.uplugin` is enabled via `uesdk gpu inspect` (`plugins.niagara_plugin == true`).
2. Author lightweight GPU-simulated emitters (`SimTarget::GPUComputeSim`) for ambient dust/rain (`<= 1,500` active particles per interior zone; `<= 4,000` for exterior rain curtains).
3. Use soft radial alpha masks and low opacity (`0.08–0.22`) for dust/steam so TSR/TAA temporal history does not streak or ghost.
4. Expose `SetVariableFloat` / `SetVariableBool` user parameters (`SpawnRateScale`, `WindVector`) so `ASDKEnvironmentController` scales spawn rate cleanly across weather/scalability modes (auto-throttling in `Eco` / `Performance`).

## References

- See [references/atmospheric-particulates-niagara.md](references/atmospheric-particulates-niagara.md) for UE 5.8 `UNiagaraComponent` parameter bindings and TSR transparency budgets.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for `NiagaraSystem` asset writes and level spawns.
- **Validation Procedure:** Measure GPU frame delta and overdraw via `uesdk performance analyze`; inspect PIE frames for temporal ghosting.
- **Performance Considerations:** Keep GPU emitter VRAM footprint `< 32 MB` and spawn rate scaled by GPU tier (`RTX 2050` 4 GB safe).
- **Known Limitations:** Heavy translucent sprite overlap increases fillrate cost sharply at 1080p Native; pair with soft particle fade.
- **Recovery Procedure:** Deactivate `UNiagaraComponent` (`DeactivateImmediate()`) or scale `SpawnRateScale = 0.0` in `Eco` profile.
- **Acceptance Criteria:** Crisp atmospheric motion cues without overdraw hitches (`>= 40 FPS` at 1080p) or TSR smearing.

## ARC 04.2 specialist handoff

- Wind advection and direction come from the shared `ue-environmental-wind` snapshot; precipitation forcing/phase from `ue-dynamic-weather`; wetness/splash placement from `ue-surface-water-and-capillarity`; snow drift from `ue-snow-ice-cryosphere`.
- For fire/smoke/embers along disturbance fronts use `ue-environmental-disturbance-recovery`.
- Always pair with `ue-environmental-visual-assessment` (overdraw, soft-particle banding, bounds artifacts) and `ue-environmental-simulation-profiling` (GPU particle cost per tier).
