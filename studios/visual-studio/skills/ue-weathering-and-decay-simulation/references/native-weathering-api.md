# Native Unreal 5.8.4 notes

- `UMaterialParameterCollection` (`MaterialParameterCollection.h`): holds `ScalarParameters` and `VectorParameters`; assign to materials to drive global `DecayAge`, `GlobalMoisture`, `FreezeThawCycles`, `RainDirection` without per-material updates.
- `ARuntimeVirtualTextureVolume` (`RuntimeVirtualTextureVolume.h`): references a `URuntimeVirtualTextureComponent`; used to composite macro decay masks across terrain/large surfaces. Keep separate RVTs for unrelated channels; check memory.
- `UDecalComponent`: useful for a few localised stains/leaks; costly if overused (overdraw, sorting, bounds).
- Static mesh vertex colours: `UStaticMeshComponent`/mesh build data support vertex colours; can store baked decay/exposure masks per asset for cheap per-face variation. Verify import/material usage in-editor.
- `UMaterialInstanceDynamic` / `UMaterialInstanceConstant`: per-asset overrides; avoid creating unique materials for every tiny prop (draw-call/material cost).
- Persistence: use `ue-world-simulation-state` or actor save data to store decay state; regenerate materials on load. Do not rely on transient material instance values for persistence.
- Textures: pack masks into RGBA; use compression settings that preserve masks (avoid aggressive lossy compression on channel masks where banding appears). Check 4 GB VRAM budget.
- Time-lapse verification: use Sequencer or a debug console variable to sweep `DecayAge` deterministically; capture fixed-camera frames.

All API names verified against UE 5.8.4 header paths in `D:\UE_5.8\Engine\Source\Runtime\Engine\Classes\Materials\MaterialParameterCollection.h` and renderer/component headers; final C++ signatures should be re-checked in the target engine version.
