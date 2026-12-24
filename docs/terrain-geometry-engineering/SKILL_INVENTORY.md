# ARC 02 skill inventory

Result: **180 skills / 285 capabilities** (from 173 / 276). Machine-readable copies: [`skill-inventory.json`](skill-inventory.json), [`arc02-release-manifest.json`](arc02-release-manifest.json), registry `registry/skills-v2.json`.

## New specialist skills (7, world-studio)

All seven have `status: ACTIVE_V2`, `studio: world-studio`, `license: SDK-ORIGINAL`, `intelligence_level: OFFLINE_VERIFIED`, `reference_count: 3`, exact frontmatter `---\nname: <name>\ndescription: ...\n---`, and 8–9 files each (SKILL.md, 3 references, ≥1 workflow, ≥2 templates, 1 JSON schema).

| Skill | Files | Capabilities | Description |
| --- | ---: | --- | --- |
| `ue-computational-geometry-core` | 8 | `geometry-mesh-inspect`, `geometry-mesh-optimize` | Diagnose, weld, simplify and cache-reorder triangle meshes with deterministic Rust MCP tools, then hand the verified mesh to Unreal Geometry Script for native StaticMesh asset creation. |
| `ue-mesh-topology-and-uv-engineering` | 8 | `geometry-uv-pack` | Plan and verify UV atlases, lightmap UVs, LOD chains, welding and vertex-cache ordering with deterministic offline packing and native Unreal Geometry Script UV tools. |
| `ue-procedural-mesh-engineering` | 8 | `native-geometry-script-authoring` | Author parametric furniture, ornaments, trim and hard-surface kits with UE 5.8.4 Geometry Script primitives, sweeps, revolves, extrusions and bevels, using the Rust geometry kernel as an optional deterministic diagnostic and LOD pre-pass. |
| `ue-sdf-volumetric-modeling` | 8 | `geometry-sdf-mesh` | Compose signed-distance-field CSG (sphere, box, cylinder, torus, union, intersect, subtract), extract a watertight Surface Nets mesh with deterministic Rust MCP tools, and hand it to Unreal Geometry Script for native StaticMesh and voxel/morphology polish. |
| `ue-terrain-erosion-simulation` | 8 | `terrain-erosion-simulate` | Simulate deterministic hydraulic droplet erosion and thermal talus relaxation on bounded heightfields with Rust MCP tools, tune erosion parameters, and convert results into 16-bit heightmaps for native Unreal Landscape import and later asset creation. |
| `ue-geological-terrain-authoring` | 9 | `terrain-hydrology-analyze`, `landscape-native-import` | Design plausible geological landforms, derive drainage and material-layer masks with deterministic hydrology analysis, and import the result into native Unreal Landscape, material layers, Water and PCG workflows. |
| `ue-procedural-architecture-generation` | 8 | `geometry-architecture-generate` | Generate deterministic parametric building massing and facade kits with Rust, add doors, balconies, trim, furniture and ornaments using native Unreal Geometry Script, and assemble modular architectural assets and LODs for UE 5.8.4. |

### Per-skill artifacts

| Skill | References | Workflow | Templates | Schema |
| --- | --- | --- | --- | --- |
| `ue-computational-geometry-core` | `native-unreal-geometry-boundary.md`, `algorithms-and-limits.md`, `provenance-and-licenses.md` | `inspect-repair-and-optimize.md` | `mesh-optimize-request.json`, `udynamic_mesh_handoff.cpp` | `mesh-optimize-request.schema.json` |
| `ue-mesh-topology-and-uv-engineering` | `uv-atlas-and-lightmap-standards.md`, `topology-and-lod-troubleshooting.md`, `provenance-and-licenses.md` | `uv-layout-and-lod-chain.md` | `uv-pack-request.json`, `uv_layout_svg.py` | `uv-pack-request.schema.json` |
| `ue-procedural-mesh-engineering` | `native-unreal-geometry-script.md`, `procedural-detail-standards.md`, `provenance-and-licenses.md` | `author-furniture-and-ornament.md` | `furniture-ornament-spec.json`, `dynamic_mesh_primitives.cpp` | `furniture-ornament-spec.schema.json` |
| `ue-sdf-volumetric-modeling` | `native-unreal-volumetric-api.md`, `sdf-modeling-standards.md`, `provenance-and-licenses.md` | `author-sdf-csg-and-extract.md` | `sdf-csg-request.json`, `sdf_to_static_mesh.cpp` | `sdf-mesh-request.schema.json` |
| `ue-terrain-erosion-simulation` | `native-unreal-landscape-erosion-api.md`, `erosion-standards-and-export.md`, `provenance-and-licenses.md` | `erode-heightfield-and-export.md` | `erosion-request.json`, `heightmap_png.py` | `erosion-request.schema.json` |
| `ue-geological-terrain-authoring` | `native-landscape-layer-and-pcg-api.md`, `geology-and-hydrology-standards.md`, `provenance-and-licenses.md` | `author-geology-and-import-landscape.md` | `hydrology-request.json`, `landscape-layer-plan.json`, `terrain_derived_masks.py` | `hydrology-request.schema.json` |
| `ue-procedural-architecture-generation` | `native-architecture-and-detail-api.md`, `architecture-and-ornament-standards.md`, `provenance-and-licenses.md` | `massing-to-detailed-building.md` | `building-spec.json`, `facade_detail_handoff.cpp` | `building-spec.schema.json` |

## Extended existing skills (18)

| Studio | Skills |
| --- | --- |
| world-studio | `ue-procedural-generation`, `ue-procedural-asset-generation`, `ue-architectural-intelligence`, `ue-asset-detailing`, `ue-hard-surface-modeling`, `ue-environment-realism`, `ue-structural-detailing`, `ue-structural-engineering`, `ue-environment-storytelling`, `ue-world-level-streaming` |
| asset-production-studio | `blender-geometry-nodes`, `blender-retopology`, `blender-hard-surface`, `ue-asset-import-validation` |
| visual-studio | `ue-surface-imperfections`, `ue-shader-engineering`, `ue-compute-shaders` |
| unreal-core | `ue-native-source-intelligence` |

Each extension is an appended coordination section (not a rewrite) pointing to the relevant new specialist skill, kernel tool, and native API reference. Cross-skill coordination uses only installed SDK skill names; the upstream external names (`blender-hardsurface-modeling`, `blender-retopology-uv`, `blender-environment-kits`) appear only in provenance tables.

## Studio distribution (180 total)

| Studio | Skills |
| --- | ---: |
| asset-production-studio | 48 |
| character-studio | 26 |
| game-architect | 7 |
| gameplay-studio | 10 |
| production-studio | 16 |
| unreal-core | 13 |
| visual-studio | 39 |
| world-studio | 21 |

## Skill naming note

There is no `ue-landscape-and-foliage` skill in this SDK. A stale mention in `antigravity/skills/unreal-game-development-sdk/SKILL.md` was corrected to `ue-procedural-generation` plus the new terrain specialists. `ue-environment-realism` and `ue-procedural-generation` remain the cross-domain links for landscape/foliage realism and scatter.
