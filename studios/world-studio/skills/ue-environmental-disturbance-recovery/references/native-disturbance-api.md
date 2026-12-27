# Native Unreal 5.8.4 integration notes

- `UPCGComponent` (`Plugins/PCG/Source/PCG/Public/PCGComponent.h`): `GenerateLocal(bool bForce)` forces local regeneration; `GenerationTrigger` selects generation mode; `GenerateOnLoad`/`GenerateAtRuntime` flags; events `OnGraphGenerated` etc. Use per-cell PCG components/volumes and time-slice regeneration rather than regenerating a whole region in one frame. Mark dirty/regenerate only affected cells after disturbance/recovery changes.
- `UInstancedStaticMeshComponent` (`InstancedStaticMeshComponent.h`) and `UFoliageInstancedStaticMeshComponent` (`FoliageInstancedStaticMeshComponent.h`, inherits `UHierarchicalInstancedStaticMeshComponent`): remove/add/update instances per cell for burned/felled/regrown trees. Use `UHierarchicalInstancedStaticMeshComponent` for foliage-like culling; avoid per-frame bulk updates.
- Landscape/material masks: burn scars and flood deposits via `ARuntimeVirtualTextureVolume`/RVT or landscape weight layers; update local regions when stage changes; keep RVTs compact for 4 GB VRAM.
- `UNiagaraComponent` (`NiagaraComponent.h`): attach fire/smoke/ember systems to active front cells; use scalability/distance culling and particle bounds; no CPU per-cell emission beyond active front cap.
- Persistence: `ue-world-simulation-state` / save-data structures; serialize sparse cell deltas and event metadata, not full grids.
- World Partition: use `UWorldPartitionSubsystem`/streaming source awareness to decide active simulation cells; coarse regional grid may run regardless of streamed detail cells but bounded.
- Chaos/destruction: optional for burning/collapsing structures; keep separate from cell ecology state.

Check exact method signatures against installed UE 5.8.4 headers when implementing C++.
