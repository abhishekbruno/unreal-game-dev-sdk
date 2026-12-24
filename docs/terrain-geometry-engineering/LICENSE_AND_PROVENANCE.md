# ARC 02 license and provenance

## Summary

- All seven new specialist skills are **SDK-ORIGINAL** (MIT, same as the repository). No upstream source code, upstream `SKILL.md` text or engine source was copied into tracked files.
- 45 research repositories were evaluated. 15 permissively licensed repositories were shallow-cloned into the gitignored local vault as **reference-only** material; their licenses and HEAD SHAs are recorded in `registry/skill-provenance.json` and `registry/upstream-sources.json`.
- Zero raw archives were added to the tracked vault (`SDK RESOURCE VAULT/vault-manifest.json`: `terrain_geometry_additions = 0`; reference repositories 45, cloned 15).
- 5 repositories were rejected for adaptation because of missing licenses or copyleft terms (not cloned): `weigert/SimpleHydrology`, `libigl/libigl`, `wildmeshing/fTetWild`, `anthropics/skills`, `kevinpbuckley/unreal-engine-skills`.
- 9 NOASSERTION/mixed-license repositories (CGAL, geogram, VTK, Open3D, OpenSubdiv, assimp, OpenSCAD, Blender, georust/geo) were consult-only and not cloned.

## License matrix of accepted reference clones

| Repository | License | License file verified in clone | Tracked files copied? |
| --- | --- | --- | --- |
| SebLague/Hydraulic-Erosion | MIT | `LICENSE` | None |
| dandrino/terrain-erosion-3-ways | MIT | `LICENSE.txt` | None |
| rj00a/heightmap-erosion | MIT | `LICENSE` | None |
| zeux/meshoptimizer | MIT | `LICENSE` | None |
| jpcy/xatlas | MIT | `LICENSE` | None |
| elalish/manifold | Apache-2.0 | `LICENSE` | None |
| Stoeoef/spade | Apache-2.0 | `LICENSE` | None |
| mapbox/earcut | ISC | `LICENSE` | None |
| mapbox/delaunator | ISC | `LICENSE` | None |
| Auburn/FastNoiseLite | MIT | `LICENSE` | None |
| fakersno/perihelion | MIT | `LICENSE` | None |
| HumSaw/furngen | MIT | `LICENSE` | None |
| EL4CTEO/blender-skills | MIT | `LICENSE` | None |
| kevinpbuckley/Vibe3D | MIT | `LICENSE` | None |
| Nyxera0x/blueprint | MIT | `LICENSE` | None |

Reference clones remain inside `.local/resource-vault/extracted/arc02-research/`, which is gitignored. The raw API manifest remains inside `.local/resource-vault/manifests/arc02-terrain-research.json` (also gitignored); its machine-readable summary and provenance rows are tracked under `docs/terrain-geometry-engineering/` and `registry/`.

## Provenance disposition counts (ARC 02 rows)

| Disposition | Count | Meaning |
| --- | ---: | --- |
| `TERRAIN_GEOMETRY_REFERENCE` | 15 | Cloned reference-only, permissive license verified |
| `TERRAIN_GEOMETRY_RESEARCH_ONLY` | 25 | Metadata/consult only (16 permissive non-cloned + 9 NOASSERTION non-cloned); not copied |
| `REJECTED_TERRAIN_RESEARCH_RESTRICTED` | 5 | No license or copyleft; not cloned, not adapted |
| **Total ARC 02 rows** | **45** | |

## Engine and API provenance

Unreal Engine 5.8.4 header signatures cited in skill references were verified read-only from the local installation. Only API signatures, parameter names and documented behavior descriptions were summarized; no Epic Games source code or proprietary content is included in tracked files. Unreal Engine and Epic Games are trademarks of Epic Games, Inc.; this repository does not redistribute the engine.

## Third-party code in the Rust kernel

`crates/sdk-geometry` is original SDK Rust code. Its only dependencies are `serde`, `serde_json`, `sdk-core` and `sdk-security` (workspace crates already under the existing lockfile). No third-party geometry library is vendored or linked. Python templates (`uv_layout_svg.py`, `heightmap_png.py`, `terrain_derived_masks.py`) use only the Python standard library.

## Public-release hygiene

- No private URLs, credential material, paid API endpoints or machine-specific user paths (`Path.home()` values or user-profile directories) are present in tracked ARC 02 docs, skills or tests.
- Third-party repositories with unclear licensing remain outside tracked content.
- The existing tracked vault license files (`THIRD_PARTY_NOTICES.md`, `UnrealEngine5-Skills.MIT.txt`, `agent-unreal.MIT.txt`, `cc-blender-skill.MIT.txt`, `scenario-skills.MIT.txt`) are unchanged.
