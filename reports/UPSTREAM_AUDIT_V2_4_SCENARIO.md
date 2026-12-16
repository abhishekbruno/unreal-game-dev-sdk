# Upstream Audit & Selective Integration Report — Scenario Agent Skills v0.64.0 (SDK V2.4)

## Archive Provenance & Triage

| Archive | SHA-256 Prefix / License | Total Definitions | Disposition | Adopted Into SDK |
|---|---|---|---|---|
| `skills-main (2).zip` (`@scenario-labs/skills` v0.64.0) | `ccc4ab36938f` / **MIT** (`Copyright (c) 2026 Scenario Inc.`) | **207** `SKILL.md` across Unreal, Blender, Maya, 3dsMax, ZBrush, Godot, Unity, Roblox, Scenario SaaS | **SELECTIVE_MIT_CONVERSION** (26 local skills reviewed: **14 new** + **13 enriched**, 0 paid SaaS or proprietary DCCs installed) | `unreal/Python/scenario_unreal_expert/`, `studios/asset-production-studio/`, `studios/unreal-core/skills/ue-expert-toolkit/`, `studios/production-studio/skills/ue-pipeline-automation/` |
| `awesome-3d-skills-main.zip` | **CC0-1.0** | Curated link index only (151 files, screenshots/links) | **INDEX_AUDITED_NO_SKILLS_COPIED** | None (attribution index only) |

## 1. Unreal Expert Integration (10/10 Audited)

- **New Antigravity Skills (`2`)**:
  - `ue-expert-toolkit` (`studios/unreal-core/skills/ue-expert-toolkit/`): Master protocol, `ue_5.8_traps.md`, Python reliability references, and host/editor scripts.
  - `ue-pipeline-automation` (`studios/production-studio/skills/ue-pipeline-automation/`): Headless `ue_pipeline.py` / `ue_contact_sheet_job.py` / `ue_pipeline_job.py` import & QA automation.
- **Reference Enrichments on Existing SDK Skills (`8`)**:
  - `ue-animation-system`, `ue-sequencer-cinematics`, `ue-gameplay-framework`, `ue-lighting-and-lumen`, `ue-materials-rendering`, `ue-profiling-and-optimization`, `ue-niagara-effects`, `ue-world-level-streaming` — each enriched with `references/scenario-{critique,expert-notes,gui-paths,procedures,sources}.md` and companion scripts (`ue_light.py`, `ue_materials.py`, `ue_world.py`, `ue_perf.py`, `ue_cine.py`, `ue_anim.py`, `ue_gameplay.py`, `ue_vfx.py`).
- **Windows 11 + UE 5.8.4 Engine Verification & Fixes Applied**:
  - `ue_env.py`: Added `C:/..H:/UE_5.*`, `UE_ENGINE_ROOT` discovery, Windows `GlobalMemoryStatusEx` RAM check, and `vswhere.exe` MSVC BuildTools preflight.
  - `ue_run.py`: Added `CREATE_NEW_PROCESS_GROUP` + `taskkill /F /T /PID` owned-process termination on Windows and explicit `proc.stdout.close()` handle cleanup.
  - `ue_gameplay.py` & `ue_pipeline.py`: Added `Win64` `Build.bat` and Windows `UnrealEditor.exe` / `UnrealEditor-Cmd.exe` / `RunUAT.bat` resolution.
  - `ue_audit.py` **(Live UE 5.8.4 Fixes Discovered During Execution)**:
    1. UE 5.8 Python does not expose `unreal.ObjectRedirector` directly (`AttributeError` in `run_scenario_ue_audit.py`); updated to use `getattr(unreal, "ObjectRedirector", None)` and `asset.get_class().get_name() == "ObjectRedirector"`.
    2. `StaticMeshEditorSubsystem.get_simple_collision_count(asset)` omits `body_setup.agg_geom.convex_elems` hulls (returning `0` on `SM_HighPressureManifold` despite `4` saved convex hulls); added `_simple_collision_total()` combining primitive + convex hull counts.

## 2. Blender Expert Integration (15/15 Harmonized with `cc-blender-skill`)

- Installed all 15 Scenario MIT Blender toolkits (`bx_audit.py`, `bx_hardsurface.py`, `bx_export.py`, `bx_light.py`, `bx_materials.py`, `bx_uvbake.py`, `bx_gn.py`, `bx_retopo.py`, `bx_rig.py`, `bx_sculpt.py`, `bx_anim.py`, `bx_blockout.py`, `bx_kits.py`, `bx_hair.py`, `bx_gp.py`, `bx_previs.py`) under `studios/asset-production-studio/scripts/scenario_blender/`.
- Created **10 non-overlapping Blender skills** (`blender-scene-audit`, `blender-hard-surface`, `blender-geometry-nodes`, `blender-blockout-kits`, `blender-retopology`, `blender-rigging`, `blender-sculpting`, `blender-hair-groom`, `blender-grease-pencil`, `blender-previs`) and enriched **5 existing `cc-blender-skill` packages** (`blender-animation`, `blender-export`, `blender-lighting`, `blender-materials`, `blender-uv-texturing`) instead of duplicating services.

## 3. Selective Creative Local Skills (`₹0`) & Exclusions

- **Included (`2` pure local Blender skills)**: `pbr-patina-weathering` (`scenario-patina-retexture`) and `blender-orbit-review` (`scenario-orbit-views`) under `studios/asset-production-studio/skills/`.
- **Excluded (`180` definitions)**: Paid Scenario SaaS image/video generators (`scenario-kling`, `scenario-meshy`, `scenario-rodin`, `scenario-runway`, cloud `scenario-quality-gate`, etc.) and unsupported/commercial DCCs (`maya`, `3dsmax`, `zbrush`, `roblox`, `godot`, `unity`).
