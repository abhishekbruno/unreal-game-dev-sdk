# Provenance and Licenses — `ue-geological-terrain-authoring`

## Original SDK work

The hydrology implementation in `crates/sdk-geometry/src/terrain.rs` (priority-flood depression filling, D8 flow accumulation), the derived-mask template and all guidance here are original SDK work. Priority-flood concepts follow published hydrology literature (Barnes et al. 2014 concept) and permissive reference implementations; no third-party source is copied.

## Inspected references

| Resource | License verified | Knowledge extracted | Disposition |
| --- | --- | --- | --- |
| `weigert/SimpleHydrology` | No license detected | Depression fill -> flow accumulation -> stream network pipeline organization | Concept reference only; not vendored; no code copied |
| `dandrino/terrain-erosion-3-ways` | MIT | Erosion/hydrology pass comparison concepts | Reference only; no code copied |
| `rj00a/heightmap-erosion` | MIT | Heightfield data layout and workflow patterns | Reference only |
| `EL4CTEO/blender-skills` (`blender-environment-kits`) | MIT | Heightmap/terrain workflow and scatter-by-slope conceptual taxonomy | Cross-skill taxonomy reference; no files copied |
| `chetchanzq-afk/procedural-scene-kit` | MIT (reported) | Scene kit organization ideas | Not adapted; no code used |
| Unreal Engine 5.8.4 headers and plugin directories (`LandscapeProxy.h`, `Landscape.h`, `LandscapeLayerInfoObject.h`, `PCGComponent.h`, Water/Landmass plugin layout) | Epic EULA (not redistributable) | Native class/function names, options, plugin presence | API guidance only; no engine source copied |

Raw research clones remain under gitignored `.local/resource-vault/extracted/arc02-research/`; no upstream archives, source files or assets are committed.
