# Provenance and Licenses — `ue-procedural-mesh-engineering`

## Original SDK guidance

All text, workflows, schemas and templates in this skill are original SDK work. The native C++ template is a reference snippet written against public UE 5.8.4 API names; it is not compiled by the SDK workspace and is not shipped as an engine plugin.

## Inspected references

| Resource | License verified | Knowledge extracted | Disposition |
| --- | --- | --- | --- |
| Unreal Engine 5.8.4 installed headers (`D:\UE_5.8\Engine\Plugins\Runtime\GeometryScripting\...`) | Epic EULA (not redistributable) | Function names, signatures, header paths, option struct fields | API names and guidance only; no engine source copied |
| `EL4CTEO/blender-skills` (`blender-hardsurface-modeling`, `blender-geometry-nodes`, `blender-retopology-uv`) | MIT (repository root checked) | DCC-side modeling/UV workflow taxonomy and furniture/ornament modeling habits | Cross-skill reference; no files copied |
| `HumSaw/furngen` | MIT | Constraint-driven furniture module layout concepts | Concept reference only; no code copied |
| `TriAxis-Games/RealtimeMeshComponent` | MIT | Runtime procedural mesh performance considerations | Reference only; native UE alternatives documented instead |
| `zeux/meshoptimizer` | MIT | Vertex-cache and simplification concepts behind the companion Rust skill | Original Rust implementation; see `ue-computational-geometry-core` |
| `elalish/manifold` | Apache-2.0 | Watertight boolean/manifold quality expectations | Concept reference only |

Raw clones remain in gitignored `.local/resource-vault/extracted/arc02-research/`; no upstream source or assets are committed.
