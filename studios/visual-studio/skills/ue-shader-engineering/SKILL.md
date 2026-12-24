---
name: ue-shader-engineering
description: "Compile and validate HLSL vs_6_0/ps_6_0/cs_6_0 shaders via Windows SDK dxc.exe in isolated temp directories with diagnostic parsing."
---

# ue-shader-engineering

- **Studio:** `visual-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `LLVM-NCSA / SDK-ORIGINAL` (EPIC-R03 DirectXShaderCompiler + crates/sdk-rendering/src/shader.rs)
- **Associated Capability ID:** `shader-hlsl-dxc-validation`

## Purpose & Scope
Compile and validate HLSL vs_6_0/ps_6_0/cs_6_0 shaders via Windows SDK dxc.exe in isolated temp directories with diagnostic parsing.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `validate_hlsl_shader`
- **MCP Tools:** `shader_validate_hlsl`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** cargo test -p sdk-rendering ran 7 live dxc.exe shader validation cases.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Standalone DXC validates pure HLSL; full Unreal .usf permutation macros require Unreal Editor ShaderCompileWorker.

## Advanced Geometry & Terrain Coordination (ARC 02)

- Architecture kits should share trim-sheet/atlas material families so repeated modules stay cheap; material-slot guidance is in [`ue-procedural-architecture-generation`](../../../world-studio/skills/ue-procedural-architecture-generation/SKILL.md) and [`ue-procedural-mesh-engineering`](../../../world-studio/skills/ue-procedural-mesh-engineering/SKILL.md).
- Landscape material layers (`ULandscapeLayerInfoObject`, landscape layer blends) and derived geological masks are documented in [`native-landscape-layer-and-pcg-api.md`](../../../world-studio/skills/ue-geological-terrain-authoring/references/native-landscape-layer-and-pcg-api.md); keep 2-4 active layers per region for the 4 GB target.
- Signed-distance fields baked with native `BakeSignedDistanceToVolumeTexture` can power dissolve/soft-intersection material tricks; see [`ue-sdf-volumetric-modeling`](../../../world-studio/skills/ue-sdf-volumetric-modeling/SKILL.md).
