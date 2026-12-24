# ARC 02 limitations and remaining gaps

This file states what was **not** done or cannot be claimed, to prevent over-certification. Maturity model: L0 discovered, L1 documented, L2 actionable, L3 executable (with executable tests), L4 component verified (offline), L5 live Unreal certified (requires authorized live validation evidence).

## Maturity achieved

| Artifact | Maturity | Basis |
| --- | --- | --- |
| 7 new skills (guidance, references, workflows, templates, schemas) | **L2 actionable** for native steps; **L3/L4** where backed by verified kernel tools/Python templates | Markdown/JSON/schema files validated; Python templates exercised by pytest; Rust kernel + MCP exercised by cargo tests |
| 7 `NATIVE_RUST` capabilities | **L4 component verified (offline)** | `OFFLINE_VERIFIED`, cargo workspace tests, MCP stdio CLI fixture, router tests, release-binary validation |
| 2 `KNOWLEDGE_ONLY` native handoffs (`native-geometry-script-authoring`, `landscape-native-import`) | **L2 actionable guidance** | API signatures verified from local UE 5.8.4 headers; no C++ template compiled against UE and no live editor run |
| Native `.uasset`/Landscape/PCG/Water asset creation | **Not L5** | Requires operator-approved UE 5.8.4 project fixture; not run in this ARC |

## Explicit limitations

1. **No live Unreal Editor certification (L5 not claimed).** None of the C++ handoff templates (`udynamic_mesh_handoff.cpp`, `dynamic_mesh_primitives.cpp`, `sdf_to_static_mesh.cpp`, `facade_detail_handoff.cpp`) were compiled or executed inside UE 5.8.4 in this ARC. They cite verified 5.8.4 header signatures, but 5.8.4 minor-version behavior, module setup, build flags and asset-save results must be validated in an authorized disposable project before claiming live certification. No `.uasset`, `.umap` or Content file was created by the kernel tools.
2. **Kernel is a bounded offline pre-pass, not a production DCC/modeling engine.**
   - Mesh inspection covers topology/orientation/degenerate/duplicate/boundary/signed-volume basics; it does not cover UV quality, tangents, materials, skinning, collision or self-intersection resolution.
   - Mesh optimization does deterministic weld/cache reorder/cluster simplification; it is not artist retopology, preserves no UV seams/skin weights/morph targets by itself, and cannot be treated as an automatic production LOD generator.
   - UV packing packs supplied rectangles only; it does not cut seams or unwrap meshes.
   - SDF supports hard min/max CSG and translate only (no smooth blends, rotations, UVs, tangents, materials); surface is closed only when the iso-surface stays within the grid bounds; extraction cost grows cubically with resolution (max 96 per axis).
   - Heightfields are capped at 257×257 (66,049 cells); whole-world landscapes require tiling or native Landscape tools. Priority-flood fills closed basins to spill elevation; it is not a lake-retention, groundwater or sediment-transport model.
   - Architecture generation emits massing/facade shells with storey/bay/window/mullion/roof logic; it does not generate doors, stairs, interiors, balconies, ornaments, structural analysis or code-compliance; shells are not welded into one manifold and carry no UVs/materials/LODs/collision.
3. **Native API reference drift risk.** Header signatures were verified against the local UE 5.8.4 installation, but API behavior, plugin enablement (Geometry Script, PCG, Water Experimental) and project settings must be re-checked when engine version changes. Unreal is a trademark of Epic Games; no engine source is included.
4. **Discovery coverage.** `websearch` was unavailable (HTTP 402 payment required); discovery relied on GitHub API search, `git ls-remote`, `raw.githubusercontent.com` and shallow clones. Some external skill libraries may not be indexed by those 17 queries. Unlicensed/NOASSERTION repositories were intentionally not cloned or adapted.
5. **Hardware/performance evidence.** No wall-clock benchmarks were recorded for ARC 02 kernels or native UE steps on the target i5-11400H / RTX 2050 4 GB / 16 GB machine. Budget guards are enforced, but performance claims are not certified.
6. **L5/live dependencies existing before ARC 02.** Existing project-level limitations remain (see `docs/spatial-simulation-engineering/REMAINING_UNKNOWNS.md` and `ARC_STATUS.md`): authorized live editor certification, full authenticated Epic pagination, bridge mutation approvals, and unrelated legacy gaps are unchanged. Host Python still lacks optional `opencv-python`/`mediapipe` for `CE-R02`, and `EPIC-R09` legacy MetaHuman DNA Calibration remains quarantined.
7. **Not done intentionally:** no standalone application, no new SDK architecture beyond the shared registry/router/MCP wiring, no Project Ironvale initialization, no unrelated Unreal project edits, no paid services (`₹0` spend).

## Next authorized verification step (to reach L5)

Using an operator-approved disposable UE 5.8.4 project: enable Geometry Script/PCG/Water plugins as required, compile a thin C++/Python/Blueprint fixture that invokes one Geometry Script handoff (e.g. create a `UStaticMesh` from `geometry_mesh_optimize` or `geometry_sdf_mesh` output) and one Landscape import from `heightmap_png.py`, save the assets, reopen the project, read back bounds/materials/layers and screenshot evidence, then update capability evidence to `LIVE_VERIFIED` only if every check passes.
