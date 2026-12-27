# External skill scorecard (ARC 04.2)

Scores use the weighted rubric: engineering accuracy 20%, technical depth 20%, native Unreal applicability 20%, actionable workflows 15%, licensing 10%, hardware suitability 10%, maintainability 5%. Ratings are editorial assessments over pinned inspected files, not runtime certifications. Component scores are recorded in RESEARCH_MANIFEST.json.

## Independent discovery candidates

| Candidate | Pinned commit | Licence | Decision | Score | Rationale |
| --- | --- | --- | --- | ---: | --- |
| mrSutivu/Unreal-Engine-5-C-Expert-Skills | `b48c4902c1ed` | MIT? none found (no LICENSE file) | REJECTED | 64 | 132 plain Markdown C++ tip files; no SKILL.md frontmatter and no licence file found. Not an environmental specialist source; no text adapted. |
| DragonKingIO/ai-game-dev-assistant | `13db5af6a502` | MIT | ACCEPTED_REFERENCE_ONLY | 75 | One ai-game-studio skill plus CLI/Colab cloud workflows; acceptance-matrix staging reviewed as workflow reference only. Cloud/Colab path excluded by zero-cost local policy; no environmental specialist depth. |
| emrewyt/apex-re | `69403acea221` | MIT | REJECTED | 72 | Binary reverse-engineering/decompilation skill; out of scope for environmental engineering and carries dual-use security sensitivity. Not adopted. |
| abhishekbruno/unreal-game-dev-sdk | `c259e8047e9c` | MIT (fork of this SDK) | ALREADY_COVERED | 68 | Clone at f259/HEAD commit c259e80 duplicates this SDK's own skills; no new upstream material. |
| AdaSeraph/agy-ue-studio | `484df98b9ae3` | MIT (includes third-party notices) | ACCEPTED_REFERENCE_ONLY | 84 | Large Antigravity UE plugin (212 SKILL.md incl. terrain-data/landscape editor automation). Terrain skills rely on server-side Mapbox tiles and API tokens; zero-cost native landscape/geospatial guidance already covered. Consulted as reference only; no scripts executed. |
| liuli-zsl/antigravity-unreal-engine-skills | `de9b980d33d4` | MIT (Epic-derived) | ALREADY_COVERED | 74 | Antigravity plugin wrapping Epic's UE 5.8/5.9 MCP skills; overlaps SDK native bridge and Epic reference review already recorded. |
| Ezyrath/antigravity-skills | `c7f8e55fc710` | MIT | ACCEPTED_REFERENCE_ONLY | 76 | Curated generic Antigravity skills incl. UE compile/headless test runbook and MCP guide; corroborates headless fixture procedure only, no environmental specialist content. |
| HY031116/unreal-antigravity-acp | `5f97cb1efd30` | No LICENSE file found | REJECTED | 60 | Connects Antigravity CLI to UE 5.9 Custom ACP; out-of-version (5.9) and unlicensed; managed bridge remains the supported path. |

## Wave 1 external skill packages (re-validated from ARC 04.1)

Wave 1 package decisions remain unchanged: 39 selected packages across six skill repositories were inspected in ARC 04.1. Two packages (scenario-unreal-world-building, vegetation-artist) contributed knowledge adaptations; unlicensed or UE-5.9-only packages were rejected; the remainder were reference-only, already covered or future candidates. Wave 2 added eight independent candidate repositories, cloned into gitignored `.local/arc04-skill-discovery` and scored above. No external skill package was copied into the SDK; all new specialists are SDK-original prose with deterministic scripts.

## Wave 2 engineering references

| Pinned repository | Licence | Decision | Score |
| --- | --- | --- | ---: |
| CesiumGS/cesium-unreal | Apache-2.0 | ACCEPTED_KNOWLEDGE_ADAPTATION | 86 |
| tordanik/OSM2World | MIT | ACCEPTED_REFERENCE_ONLY | 80 |
| OpenDroneMap/ODM | AGPL-3.0 | ACCEPTED_REFERENCE_ONLY | 76 |
| PDAL/PDAL | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 82 |
| doyubkim/fluid-engine-dev | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 78 |
| OSGeo/gdal | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 84 |
| InteractiveComputerGraphics/SPlisHSPlasH | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 78 |
| firelab/farsite | None | REJECTED | 0 |
| OpenFOAM/OpenFOAM-dev | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 72 |
| NVIDIA/gvdb-voxels | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 78 |
| DualSPHysics/DualSPHysics | LGPL-2.1 | ACCEPTED_REFERENCE_ONLY | 68 |
| openalea/openalea | None | REJECTED | 43 |
| thunil/mantaflow | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 78 |
| openalea/plantgl | NOASSERTION | ACCEPTED_KNOWLEDGE_ADAPTATION | 70 |
| openalea/plantlab | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 66 |
| jbouny/fft-ocean | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 75 |
| openalea/lpy | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 67 |
| openalea/mtg | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 70 |
| GPUOpen-Effects/FidelityFX-SDK | None | REJECTED | 0 |
| taichi-dev/taichi_elements | MIT | ACCEPTED_REFERENCE_ONLY | 76 |
| wave-harmonic/crest | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 81 |
| NOAA-EMC/WW3 | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 70 |
| taichi-dev/taichi | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 77 |
| google/filament | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 81 |
| adventuresincausality/game-development-constitution | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 70 |
| a5c-ai/babysitter | MIT | ACCEPTED_REFERENCE_ONLY | 75 |
| mbedward/farsite | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 71 |
| GPUOpen-LibrariesAndSDKs/FidelityFX-SDK | None | ACCEPTED_REFERENCE_ONLY | 70 |
| InteractiveComputerGraphics/PositionBasedDynamics | MIT | ACCEPTED_REFERENCE_ONLY | 78 |
