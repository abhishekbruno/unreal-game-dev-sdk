# Provenance and Licenses — `ue-procedural-architecture-generation`

## Original SDK work

The parametric building generator in `crates/sdk-geometry/src/architecture.rs`, all guidance, templates and schemas in this skill are original SDK work. No third-party generator code is copied.

## Inspected references

| Resource | License verified | Knowledge extracted | Disposition |
| --- | --- | --- | --- |
| `Nyxera0x/blueprint` (cloned) | MIT | Floor-plan/sketch-to-house generation workflow organization and room/building assembly stages | Concept reference only; no code copied |
| `HumSaw/furngen` (cloned) | MIT | Constraint-driven furniture/module layout concepts | Concept reference; feeds furniture recipes in `ue-procedural-mesh-engineering` |
| `EL4CTEO/blender-skills` (`blender-hardsurface-modeling`, `blender-environment-kits`, `blender-retopology-uv`) | MIT (repo root checked) | Hard-surface/ornament kit and UV workflow taxonomy | Cross-skill reference; no files copied |
| `kevinpbuckley/Vibe3D` (`modeling` skill clone) | MIT | Modeling service/tool decomposition ideas for agent skills | Concept reference only |
| Unreal Engine 5.8.4 headers (`MeshPrimitiveFunctions.h`, `MeshBooleanFunctions.h`, `MeshModelingFunctions.h`, `CreateNewAssetUtilityFunctions.h`, `InstancedStaticMeshComponent.h`, `PCGComponent.h`) | Epic EULA (not redistributable) | Native API names/signatures and module layout | API guidance only; no engine source copied |

Raw clones stay under gitignored `.local/resource-vault/extracted/arc02-research/`; no external files or assets are committed.
