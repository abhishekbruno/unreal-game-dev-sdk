---
name: ai-asset-pipeline
description: "Coordinate Fooocus/SDXL concept generation, Hunyuan3D-2 mesh reconstruction, Blender cleanup/FBX export, and guarded UE 5.8 import with local GPU or Colab (uccb) backends at ₹0 cost."
---

## Antigravity & SDK V2.3 Execution Contract

- **Studio:** `asset-production-studio`
- **Target Tools:** Optional Fooocus/SDXL, Optional Hunyuan3D-2, Local GPU or Google Colab (`uccb` MCP), Blender `4.5.9+`, UE `5.8.4`
- **Upstream Provenance:** Original SDK V2.3 specification (`MIT License`) — zero code copied from unlicensed upstream repositories
- **Associated Capability ID:** `ai-concept-to-unreal-pipeline`
- **Supported Execution Route:** `RUST_NATIVE` preflight (`uesdk assets pipeline-preflight`, MCP `preflight_asset_pipeline`) + guarded `unreal-antigravity-bridge`

## Technical Workflow

1. Run `uesdk assets pipeline-preflight --spec <job.json>` to detect host GPU VRAM, Blender availability, optional Colab `uccb` backend, and zero-cost compliance.
2. **VRAM Gating:** On GPUs with `<= 4096 MB` VRAM (e.g., `RTX 2050`), disallow unquantized local `Hunyuan3D-2` inference; route automatically to optional Google Colab (`uccb_prepare_job` / `uccb_prepare_colab_cell`) or native Blender procedural/hard-surface synthesis.
3. Track every generated intermediate (concept `.png`, raw `.glb`, Blender-cleaned `.fbx`, collision hull) with SHA-256 hashes and owned PIDs — **never** terminate unrelated host processes.
4. Validate `.glb` / `.fbx` binaries (`uesdk assets validate`) before executing guarded Unreal Interchange/FBX import.

## References

- See [references/fooocus-hunyuan-colab-local.md](references/fooocus-hunyuan-colab-local.md) for backend selection, cancellation, and artifact hashing contracts.
