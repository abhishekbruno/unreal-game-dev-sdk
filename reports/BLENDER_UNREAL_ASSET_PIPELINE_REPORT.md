# Blender-to-Unreal Professional Asset Pipeline Report — SDK V2.3

## Pipeline Architecture & Rust Services

- **Toolchain Discovery**: `uesdk assets blender-check` / `sdk_mcp::blender_status` (`Blender 4.5.9 LTS` verified via `--version`).
- **Binary Header & Integrity Checks**: `sdk-assets` now validates both `.glb` (`inspect_glb_header`) and `.fbx` (`inspect_fbx_header`, Kaydara binary version `7400+` and ASCII `; FBX`) with SHA-256 package digests.
- **Native UE 5.8 Import & Guardrails**: `benchmarks/industrial-realism/scripts/import_blender_assets.py` executes `unreal.AssetImportTask` with `FbxImportUI`, material slot binding to `/Game/IndustrialRealism/Materials/M_IndustrialLayeredPBR` child instances (`MI_M_Blender_*`), `StaticMeshEditorSubsystem.set_lods` (3 LODs), and convex collision hull verification (`set_convex_decomposition_collisions` when UE 5.8 Interchange skips `UCX_` hulls).

## Exported & Imported Industrial Props (`IndustrialRealism`)

Generated cleanly under headless `Blender 4.5.9 LTS` (`benchmarks/industrial-realism/scripts/blender_generate_industrial_props.py`):

| Asset | Blender Tris | FBX Size & Version | FBX SHA-256 Prefix | GLB Size | UE LODs | UE Convex Colliders | UE Bounds (cm) | Material Slots Bound |
|---|---|---|---|---|---|---|---|---|
| `SM_HighPressureManifold` | 8,736 | 234,460 B (`v7400`) | `714c900dea78` | 1,510,480 B | 3 | 4 | `216.0 x 104.5 x 116.5` (`min_z=0.0`) | 5 (`MI_M_Blender_*`) |
| `SM_SwitchgearCabinet` | 4,188 | 127,116 B (`v7400`) | `974e60e9d468` | 1,332,612 B | 3 | 1 | `80.1 x 146.0 x 222.0` (`min_z=0.0`) | 5 (`MI_M_Blender_*`) |

## Persistence & Visual Refinement Loop Verification

1. **Initial Critique & Correction**: First D3D12 Lumen capture revealed an overly dimpled `1.8`-amplitude sinusoidal normal map (`T_IndustrialSteel_N.png`) on painted metal surfaces and away-facing manifold handwheels.
2. **Correction Applied**: Regenerated subtle `0.28`-amplitude rolled sheet-steel micro-grain textures, rotated `Blender_HighPressureManifold_Hall` by `180°` yaw to face the walkway, re-imported in `UE 5.8.4`, and verified clean reload.
3. **Reopen Persistence & Live Loopback MCP (`127.0.0.1:51196/mcp`)**:
   - Evidence: `evidence/Runtime/reopen_persistence_v23.json`.
   - `GetWorldState` returned `level=/Game/IndustrialRealism/Maps/L_IndustrialRealism`, `dirtyPackages: []`, `all_assets_persisted: true` across all 10 imported assets and 3 placed actors (`Blender_HighPressureManifold_Hall`, `Blender_Switchgear_HallEast`, `Blender_Switchgear_PowerRoom`).
4. **D3D12 Lumen Visual Evidence**:
   - `evidence/After/v23_blender_manifold_hall.png` (1,303,608 bytes)
   - `evidence/After/v23_blender_switchgear_powerroom.png` (1,340,443 bytes)
   - `evidence/After/v23_blender_machinery_hall.png` (1,297,745 bytes)
