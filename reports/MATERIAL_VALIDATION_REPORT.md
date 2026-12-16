# Material Validation Report (SDK V2.2)

**Specification Input:** [benchmarks/industrial-realism/Saved/Specs/materials_spec.json](../benchmarks/industrial-realism/Saved/Specs/materials_spec.json)  
**Validation Tool:** `uesdk.exe materials validate` & UE 5.8.4 `MaterialEditingLibrary`  
**Status:** `PASS` (`9 / 9` material specs valid; `12` Unreal material packages verified on disk and live after editor reopen)

## 1. Procedural Texture Pipeline (`512x512` Tileable PBR Sets)

Generated deterministically by [scripts/procedural_pbr_textures.py](../scripts/procedural_pbr_textures.py) (`18` PNG files imported as Unreal `Texture2D` assets):

| Surface Preset | Channels Generated | Compression / Color Space |
|---|---|---|
| `concrete` | Albedo (`sRGB=true`), Normal (`TC_Normalmap`, `sRGB=false`), ORM (`TC_Masks`, `sRGB=false`) | Aggregate grain, formwork joints, surface roughness variation (`0.70–0.94`) |
| `brushed_steel` | Albedo, Normal, ORM | Directional anisotropic brushing (`metallic=0.95–1.0`, `roughness=0.28–0.54`) |
| `painted_steel` | Albedo, Normal, ORM | Continuous rolled industrial slate enamel + organic scuff flecks (fixed from initial tile-seam cross artifact spotted in Pass-1 critique) |
| `rusted_copper` | Albedo, Normal, ORM | Copper base oxidized patina gradient (`metallic` transition from `0.95` copper to oxide) |
| `hazard_trim` | Albedo, Normal, ORM | Diagonal safety stripe wear and edge abrasion |
| `floor_grate` | Albedo, Normal, ORM | Cross-bar height profile (`AO=0.38..0.96` depth crevice modulation) |

## 2. Master Shader & Instance Validation

- **Master Material:** `/Game/IndustrialRealism/Materials/M_IndustrialLayeredPBR` ([Evidence/Materials/master_mat_asset_validate.json](../Evidence/Materials/master_mat_asset_validate.json): `24,780` bytes, `sha256: 029c059c7b0b050047ecfed20543e0059f2a7ce7341c4da17636784332f6a205`).
- **Translucent Glass Master:** `/Game/IndustrialRealism/Materials/MI_ObservationGlass` (`BLEND_TRANSLUCENT`, `TLM_SURFACE`, `roughness=0.10`, `opacity=0.28`).
- **Rust Schema Validation (`uesdk.exe materials validate`):** Checked all `9` specs (`MI_ConcreteSlab`, `MI_ConcreteWall`, `MI_BrushedSteel`, `MI_MachineryEnamelBlue`, `MI_HazardSafetyTrim`, `MI_OxidizedCopperPipe`, `MI_FloorGrating`, `MI_ObservationGlass`, `MI_ControlIndicatorCyan`) in [Evidence/Materials/materials_validation.json](../Evidence/Materials/materials_validation.json): `all_valid: true`, `errors: []`, `warnings: []`.
- **Unreal Readback Verification:** All `12` Unreal material packages (`M_IndustrialLayeredPBR` + `11` instances including `MI_DarkStructuralSteel` and `MI_WarmFixtureLens`) confirmed present via live `AssetTools.exists` after editor reopen ([Evidence/Materials/material_assets.json](../Evidence/Materials/material_assets.json)).
- **Interactive Gameplay Actor Material Assignment:** Pass-1 screenshot review caught `WorldGridMaterial` defaults on `ARealismDoor`, `ARealismCollectible`, and `ARealismExitZone`; resolved in `build_industrial_realism.py` (`assign_component_materials`) and visually verified in Pass-2 renders (`airlock_entrance.png`, `corridor_power_room.png`, `control_room_gallery.png`).
