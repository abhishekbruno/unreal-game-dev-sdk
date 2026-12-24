# Provenance and Licenses — `ue-terrain-erosion-simulation`

## Original SDK work

The deterministic hydraulic and thermal erosion implementation in `crates/sdk-geometry/src/terrain.rs` and the 16-bit PNG writer template are original SDK work. Algorithms follow published particle/droplet hydraulic erosion and thermal talus relaxation concepts; no third-party implementation source is copied.

## Inspected references

| Resource | License verified | Knowledge extracted | Disposition |
| --- | --- | --- | --- |
| `SebLague/Hydraulic-Erosion` (cloned `238e59...`) | MIT | Droplet-based hydraulic erosion lifecycle: inertia, sediment capacity, erode/deposit, evaporation, brush radius concept | Algorithm concept reference; original Rust reimplementation |
| `dandrino/terrain-erosion-3-ways` (cloned) | MIT | Comparison of hydraulic/thermal/droplet approaches; thermal talus angle formulation concept | Algorithm concept reference; no code copied |
| `weigert/SimpleHydrology` | No license detected | Hydrology/erosion pipeline workflow ideas (fill, flow accumulation, stream extraction) | Reference only; not vendored, no code copied |
| `rj00a/heightmap-erosion` (cloned) | MIT | Rust heightfield erosion implementation patterns and performance notes | Concept reference; no code copied into SDK |
| `RaghavAgarwal08/heightmap-terrain-lab` | MIT (reported) | Heightmap lab/fixture organization | Not cloned; no code used |
| Unreal Engine 5.8.4 headers (`LandscapeProxy.h`, `LandscapeEditorCommands.h`, `LandscapeEdMode.h`) | Epic EULA (not redistributable) | Landscape Erosion/Hydro Erosion tool names, `Import`, `LandscapeImportHeightmapFromRenderTarget`, `EditorApplySpline` signatures | API guidance only; no engine source copied |

Raw research clones stay under gitignored `.local/resource-vault/extracted/arc02-research/` and are not committed. An archive without a clear license (`weigert/SimpleHydrology`) is excluded from adaptation and only logged as low-confidence concept research.
