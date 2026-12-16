# AI Asset Generation Pipeline Architecture (Original SDK V2.3)

## Stage Pipeline (`₹0` Zero-Cost Policy)

```text
Prompt / Ref Image ─▶ [Fooocus / SDXL] ─▶ Reference Image ─▶ [Hunyuan3D-2 (Local >=8GB VRAM or Colab `uccb`)]
                                                                       │
Unreal Engine 5.8 ◀─ Guarded Interchange Import ◀─ [Blender 4.5+ Bevel/UV/UCX/FBX] ◀─ Textured GLB
```

## Guardrails

- **Local vs Colab Selection:** Local `Hunyuan3D-2` requires `>= 8192 MB` free VRAM unless quantized; `RTX 2050` (`4096 MB`) routes to Google Colab (`uccb` MCP tools) or deterministic Blender `4.5.9` procedural modeling.
- **Process Ownership:** Spawned local worker processes record `(pid, job_id, command)` in Rust telemetry; cleanup cancels only SDK-owned PIDs.
- **Zero-Cost Prohibition:** Reject any endpoint or API key configuration requiring paid cloud credits or SaaS billing.
