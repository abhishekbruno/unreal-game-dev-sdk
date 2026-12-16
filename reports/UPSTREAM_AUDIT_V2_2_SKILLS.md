# Upstream Skill Audit Report (98 Supplied Skills — SDK V2.2)

**Audited Archives (`3` archives, `98` total skills):**
1. `UnrealEngine5-Skills-main.zip` (`11` skills, `50` references, `5` scripts)
2. `Unreal-MCP-Skills-main.zip` (`3` skills, `38` references, `2` scripts)
3. `unreal-engine-skills-master (1).zip` (`84` skills, `239` references, `0` scripts)

---

## 1. License & Provenance Disposition Matrix

| Archive | Skills | License Found | Target UE | Disposition | SDK V2.2 Integration Action |
|---|---:|---|---|---|---|
| **`UnrealEngine5-Skills-main.zip`** (`UnrealXu`) | `11` | **`MIT License`** (`Copyright (c) 2026 UnrealXu`) | `5.6–5.8` | **APPROVED (MIT)** | Preserved full license in [UnrealEngine5-Skills.MIT.txt](../licenses/UnrealEngine5-Skills.MIT.txt) & [THIRD_PARTY_NOTICES.md](../licenses/THIRD_PARTY_NOTICES.md). Adapted non-duplicate PCG building shape-grammar, world-interaction, log-scanning (`scan_output_log.py`), asset-checking (`quick_asset_check.py`), and pre-package performance checklist into existing studio packages without duplicating skill names. |
| **`Unreal-MCP-Skills-main.zip`** | `3` | **None (`0` license / SPDX notices across 61 files)** | `5.8` | **QUARANTINED (`NO_REDISTRIBUTION_LICENSE`)** | Zero upstream files copied. Replaced cinematic composition, environmental depth, and MCP navigation workflows with original SDK V2.2 implementations against UE 5.8.4 headers. |
| **`unreal-engine-skills-master (1).zip`** | `84` | **None (`0` license / SPDX notices across 439 files)** | `5.8–5.9.0` | **QUARANTINED (`NO_REDISTRIBUTION_LICENSE`)** | Zero upstream files copied. Contains `65` core + `4` MetaHuman + `10` `ultra-dynamic-sky` + `5` `ultra-dynamic-weather` skills (`UDS`/`UDW` require commercial marketplace purchases). Replaced prioritized rendering/atmospheric capabilities with **original ₹0 UE 5.8.4 native implementations**. |

---

## 2. Detailed Disposition of All 11 MIT-Licensed Skills (`UnrealEngine5-Skills-main.zip`)

| Upstream Skill | Overlap Check vs Existing 80 SDK Skills | Action Taken |
|---|---|---|
| `ue5-pcg-building` | Expands existing `world-studio/ue-procedural-generation` | Adapted PCG building shape-grammar (`UPCGSubdivisionBaseSettings::GrammarSelection` & UE 5.8 `RefreshRuntimeGenExecutionSource`) into [pcg-building-shape-grammar-mit.md](../studios/world-studio/skills/ue-procedural-generation/references/pcg-building-shape-grammar-mit.md). |
| `ue5-world-interaction` | Expands existing `gameplay-studio/ue-gameplay-framework` | Adapted stage-contract interaction rules into [world-interaction-patterns-mit.md](../studios/gameplay-studio/skills/ue-gameplay-framework/references/world-interaction-patterns-mit.md). |
| `ue5-debug-validation` | Expands existing `production-studio/ue-testing-debugging` | Adapted [log-triage-mit.md](../studios/production-studio/skills/ue-testing-debugging/references/log-triage-mit.md) + verified [scan_output_log.py](../studios/production-studio/skills/ue-testing-debugging/scripts/scan_output_log.py) & [quick_asset_check.py](../studios/production-studio/skills/ue-testing-debugging/scripts/quick_asset_check.py) against live `IndustrialRealism`. |
| `ue5-performance-packaging` | Expands existing `production-studio/ue-profiling-and-optimization` | Adapted [pre-package-readiness-mit.md](../studios/production-studio/skills/ue-profiling-and-optimization/references/pre-package-readiness-mit.md). |
| `ue5-architecture`, `ue5-auto-assistant`, `ue5-blueprint-workflow`, `ue5-cpp-gameplay`, `ue5-module-router`, `ue5-save-load-replication`, `ue5-ui-umg-slate` | Covered by existing MIT `quodsoler` / SDK skills (`ue-module-build-system`, `router`, `ue-blueprint-cpp-integration`, `ue-cpp-foundations`, `ue-serialization-savegames`, `ue-ui-umg-slate`) | Mapped to existing active skills cleanly to avoid duplication. |

---

## 3. Quarantined Unlicensed Archives (`87` Skills Kept Isolated)

- **`Unreal-MCP-Skills-main.zip` (`3` skills quarantined):** `ue5-cinematic-shot-language-cn`, `ue5-level-design-cn`, `unreal-mcp-navigator-cn`.
- **`unreal-engine-skills-master (1).zip` (`84` skills quarantined):**
  - Core (`65`): `ue-actors-and-components`, `ue-ai-and-navigation`, `ue-ai-toolsets`, `ue-animation-authoring`, `ue-animation-system`, `ue-asset-management`, `ue-audio-and-metasounds`, `ue-auto-landscape-materials`, `ue-automation-and-testing`, `ue-blueprint-cpp-integration`, `ue-blueprint-fundamentals`, `ue-character-and-movement`, `ue-coding-standards`, `ue-control-rig-and-ik`, `ue-core-types-and-containers`, `ue-cpp-fundamentals`, `ue-data-driven-design`, `ue-debugging-techniques`, `ue-delegates-and-events`, `ue-dynamic-wind-foliage`, `ue-editor-scripting-and-python`, `ue-enhanced-input`, `ue-game-thread-performance`, `ue-gameplay-ability-system`, `ue-gameplay-architecture-planning`, `ue-gameplay-framework`, `ue-gameplay-tags`, `ue-hair-and-grooms`, `ue-importing-content`, `ue-landscape-and-foliage`, `ue-landscape-rvt-and-grass`, `ue-levels-and-world-partition`, `ue-lighting-and-lumen`, `ue-logging-and-assertions`, `ue-master-material-authoring`, `ue-material-graph-effects`, `ue-materials-and-shaders`, `ue-memory-and-gc`, `ue-meshes-static-and-skeletal`, `ue-module-and-build-system`, `ue-mover-movement-system`, `ue-nanite-and-rendering`, `ue-navigating-engine-source`, `ue-networking-and-replication`, `ue-niagara-custom-modules`, `ue-niagara-flamethrower`, `ue-niagara-mesh-disintegration`, `ue-niagara-renderers-and-materials`, `ue-niagara-sequenced-effects`, `ue-niagara-vfx`, `ue-packaging-and-deployment`, `ue-physics-and-chaos`, `ue-pie-python`, `ue-plugins-and-modules`, `ue-profiling-and-optimization`, `ue-project-structure`, `ue-save-and-load`, `ue-sequencer-and-cinematics`, `ue-sequencer-python`, `ue-skin-weights`, `ue-statetree`, `ue-subsystems`, `ue-timers-and-async`, `ue-umg-and-slate`, `ue-web-wasm-webgpu`.
  - MetaHuman (`4`): `ue-metahuman-animator`, `ue-metahuman-creator`, `ue-metahuman-live-link`, `ue-metahuman-runtime`.
  - Ultra Dynamic Sky (`10`, optional commercial pack): `ue-uds-cinematics-rendering`, `ue-uds-clouds`, `ue-uds-fog-and-atmosphere`, `ue-uds-lighting-and-shadows`, `ue-uds-modifiers-configs-state`, `ue-uds-performance-mobile-troubleshooting`, `ue-uds-setup-and-modes`, `ue-uds-simulation`, `ue-uds-sun-moon-stars`, `ue-uds-time`.
  - Ultra Dynamic Weather (`5`, optional commercial pack): `ue-udw-material-and-screen-effects`, `ue-udw-particles-lightning-wind-sounds`, `ue-udw-random-seasons-temperature`, `ue-udw-setup-and-state`, `ue-udw-spatial-weather`.

---

## 4. Original Free UE 5.8.4 Replacements Authored (`+9` Visual Studio Skills, `89` Total)

Without copying any unlicensed upstream material or requiring paid marketplace assets (`UDS`/`UDW` remain optional user-supplied packs only), 9 original skills were authored against verified `D:\UE_5.8` headers (`SkyAtmosphereComponent.h`, `VolumetricCloudComponent.h`, `LocalFogVolumeComponent.h`, `ExponentialHeightFogComponent.h`, `SunPosition.uplugin`, `CineCameraComponent.h`, `NiagaraComponent.h`):

1. `ue-atmospheric-scattering` (`atmospheric-scattering-control` — `NATIVE_RUST` + `ASDKEnvironmentController`)
2. `ue-volumetric-clouds` (`volumetric-cloud-control` — `NATIVE_RUST` + `ASDKEnvironmentController`)
3. `ue-local-fog-volumes` (`local-fog-volume-placement` — `NATIVE_RUST` + `ASDKEnvironmentController`)
4. `ue-dynamic-weather` (`dynamic-weather-system` — `NATIVE_RUST` + `ASDKEnvironmentController`)
5. `ue-day-night-simulation` (`day-night-cycle-simulation` — `NATIVE_RUST` + `ASDKEnvironmentController`)
6. `ue-color-grading` (`color-grading-and-tonemapping` — `NATIVE_RUST` + `ASDKEnvironmentController`)
7. `ue-environmental-depth` (`environmental-depth-composition` — `PARTIALLY_VERIFIED`)
8. `ue-cinematic-lighting` (`cinematic-lighting-rig` — `PARTIALLY_VERIFIED`)
9. `ue-niagara-environmental-fx` (`niagara-environmental-particles` — `KNOWLEDGE_ONLY`)
