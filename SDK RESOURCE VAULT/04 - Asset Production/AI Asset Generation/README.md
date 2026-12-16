# Zero-Cost AI Asset Pipeline (`₹0`)

- **Skill**: [`ai-asset-pipeline`](../../../studios/asset-production-studio/skills/ai-asset-pipeline/SKILL.md) ([`fooocus-hunyuan-colab-local.md`](../../../studios/asset-production-studio/skills/ai-asset-pipeline/references/fooocus-hunyuan-colab-local.md))
- **Rust Preflight & Safety Gates**: [`crates/sdk-assets/src/pipeline.rs`](../../../crates/sdk-assets/src/pipeline.rs) (`preflight_asset_pipeline_job`, `inspect_fbx_header`, `discover_blender_installation`, `ensure_process_owned`)
- **CLI & MCP**: `uesdk assets pipeline-preflight`, `uesdk assets blender-check`, `sdk_mcp::preflight_asset_pipeline`
- **Measured Evidence (`RTX 2050 4 GB VRAM`)**: [`preflight_local_hunyuan_result.txt`](../../../evidence/Assets/preflight_local_hunyuan_result.txt), [`preflight_blender_result.json`](../../../evidence/Assets/preflight_blender_result.json)
