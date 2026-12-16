# Zero-Cost AI Asset Pipeline Architecture & Preflight Report — SDK V2.3

## Provenance Decision

The supplied `unreal-game-assets-creation-skill-main.zip` (`sha256=a22cbc0c7ba5`) lacked any redistributable open-source license and was quarantined with zero upstream files copied. An original, portable specification and Rust preflight runtime were authored instead:

- Skill documentation: `studios/asset-production-studio/skills/ai-asset-pipeline/SKILL.md` + `references/fooocus-hunyuan-colab-local.md`
- Rust runtime: `crates/sdk-assets/src/pipeline.rs`
- CLI & MCP surfaces: `uesdk assets pipeline-preflight`, `uesdk assets blender-check`, `sdk-mcp::preflight_asset_pipeline`, `sdk-mcp::blender_status`

## Supported Backends & Hardware / Zero-Cost Gating (`₹0`)

| Backend | Target Hardware / MCP Route | Minimum VRAM Gate | Cost Policy | Verification Status |
|---|---|---|---|---|
| `blender_procedural` | Local `Blender 4.5.9 LTS` headless CLI -> FBX/GLB | 512 MB | Enforced `budget_inr == 0` | **LIVE_VERIFIED** (2 props built & imported to UE 5.8.4) |
| `local_gpu` | Local Fooocus / SDXL (6,144 MB) or Hunyuan3D-2 (8,192 MB) | 6,144 / 8,192 MB | Enforced `budget_inr == 0` | **GATE_VERIFIED** (correctly blocked on 4 GB RTX 2050) |
| `google_colab_mcp` | Installed `uccb` MCP (`uccb_prepare_job`, `uccb_prepare_colab_cell`, `uccb_accept_colab_frames`) | 0 MB local VRAM | Enforced `budget_inr == 0` | **MCP_STATUS_VERIFIED** (`uccb_status` `ok: true`, transport `manual_colab`, live Colab inference not executed without remote runtime) |

## Measured Host Preflight Evidence (`evidence/Assets/`)

- Host GPU detected by `sdk-rendering`: **NVIDIA GeForce RTX 2050** (`4096 MB` dedicated VRAM, `3962 MB` free, SM6, driver `621.47`).
- `preflight_local_hunyuan.json` (`local_gpu` + `hunyuan3d2`, `budget_inr=0`):
  - **Blocked cleanly** (`allowed: false`): *"local GPU has 4096 MB dedicated VRAM, below 8192 MB required for Hunyuan3d2; switch to Google Colab MCP or Blender procedural"*
  - Automatically recommended `google_colab_mcp` (`uccb` detected locally).
- `preflight_blender.json` (`blender_procedural` + `blender_python_mesh`, `budget_inr=0`):
  - **Allowed cleanly** (`allowed: true`, `Blender 4.5.9 LTS` verified).
- **Owned-Process Isolation**: `sdk_assets::ensure_process_owned` refuses termination signals for any PID without `owned_by_sdk: true`.
- **Budget Violation Gate**: Integration test `cli_v23_fbx_validation_and_pipeline_preflight` confirms `budget_inr > 0` returns non-zero workflow failure.
