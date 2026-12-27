# Repository investigation report (ARC 04.2)

Inspected **56 unique repositories** across two research waves (28 wave-1 environmental references and 29 wave-2 advanced environmental references including PositionBasedDynamics carried from ARC 03; openalea/plantgl was pinned in both waves). Wave 2 inspected 194 selected files and 439 skill-tree paths.

Two mandatory URLs were unavailable at inspection time and were replaced transparently: `firelab/farsite` (404) was investigated via the public-domain mirror `mbedward/farsite`; `GPUOpen-Effects/FidelityFX-SDK` (404) was investigated at its new location `GPUOpen-LibrariesAndSDKs/FidelityFX-SDK`.

Every selected file is pinned by repository commit, path, byte count and SHA-256 in RESEARCH_MANIFEST.json. Inspected material includes README/licence files, solver and algorithm documentation, data-format specs, workflow documents and candidate SKILL.md packages. No downloaded script, binary or build system was executed.

| Wave | Repository | Pinned commit | Licence (observed) | Decision | Files |
| --- | --- | --- | --- | --- | ---: |
| arc04.1 | NeroJ7/Scenario-Agent-Skills | `25b154dde7e8` | MIT | ACCEPTED_REFERENCE_ONLY | 37 |
| arc04.1 | quodsoler/unreal-engine-skills | `f3742d7b6886` | MIT | ACCEPTED_REFERENCE_ONLY | 8 |
| arc04.1 | kevinpbuckley/unreal-engine-skills | `acb94992f1a1` | Unverified | REJECTED | 11 |
| arc04.1 | EpicGames/unreal-engine-skills-for-claude-code-plugin | `0e27bde2b55c` | MIT | ACCEPTED_REFERENCE_ONLY | 6 |
| arc04.1 | omer-metin/skills-for-antigravity | `e8dcf4e87379` | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 22 |
| arc04.1 | landlab/landlab | `c6da4740ae89` | MIT | ACCEPTED_REFERENCE_ONLY | 6 |
| arc04.1 | mdbartos/pysheds | `06544cd05702` | GPL-3.0 | ACCEPTED_REFERENCE_ONLY | 2 |
| arc04.1 | weigert/SimpleHydrology | `2709726934f0` | MIT per README | ACCEPTED_REFERENCE_ONLY | 5 |
| arc04.1 | weigert/SoilMachine | `74d44982949b` | MIT per README | ACCEPTED_REFERENCE_ONLY | 4 |
| arc04.1 | jblindsay/whitebox-tools | `3d7c73cf562b` | MIT | ACCEPTED_REFERENCE_ONLY | 7 |
| arc04.1 | dandrino/terrain-erosion-3-ways | `58cdebf74bf9` | MIT | ACCEPTED_REFERENCE_ONLY | 4 |
| arc04.1 | friggog/tree-gen | `01e872182a0f` | GPL-3.0 | ACCEPTED_REFERENCE_ONLY | 2 |
| arc04.1 | openalea/plantgl | `d3ce84611e1c` | CeCILL-C | ACCEPTED_REFERENCE_ONLY | 3 |
| arc04.1 | SamG-Coder/Leaf | `b4f66e6eea01` | Unverified | REJECTED | 5 |
| arc04.1 | Auburn/FastNoiseLite | `785f37a9ad76` | MIT | ACCEPTED_REFERENCE_ONLY | 6 |
| arc04.1 | jasonwebb/2d-space-colonization-experiments | `5e35b0998901` | CC BY-NC-SA 4.0 | ACCEPTED_REFERENCE_ONLY | 2 |
| arc04.1 | ebruneton/precomputed_atmospheric_scattering | `34f14e745cff` | BSD-3-Clause | ACCEPTED_REFERENCE_ONLY | 2 |
| arc04.1 | Scrawk/Brunetons-Atmospheric-Scatter | `f53b1eecd3a7` | MIT | ACCEPTED_REFERENCE_ONLY | 2 |
| arc04.1 | open-meteo/open-meteo | `6bf4270f3479` | AGPL-3.0 | ACCEPTED_REFERENCE_ONLY | 6 |
| arc04.1 | wrf-model/WRF | `e209f84a1a81` | NCAR/WRF project notice | ACCEPTED_REFERENCE_ONLY | 7 |
| arc04.1 | projectmesa/mesa | `bb602bd80cac` | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 3 |
| arc04.1 | NetLogo/models | `478b0ccc8d1d` | Per-model terms | ACCEPTED_REFERENCE_ONLY | 1 |
| arc04.1 | NVIDIA/warp | `39433fae3470` | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 6 |
| arc04.1 | AcademySoftwareFoundation/openvdb | `d59cb0cbb4cc` | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 3 |
| arc04.1 | scenario-labs/skills | `208936255772` | MIT | ACCEPTED_REFERENCE_ONLY | 35 |
| arc04.1 | arjun988/blender-skills | `7b6c2b12b00c` | MIT | ACCEPTED_REFERENCE_ONLY | 16 |
| arc04.1 | edemaistre/unreal-expert-skills | `4ef81d118962` | Unverified | REJECTED | 59 |
| arc04.1 | gamedev-superpowers/gamedev-superpowers | `dfc23ad19f39` | MIT | FUTURE_ARC_CANDIDATE | 6 |
| arc04.2 | CesiumGS/cesium-unreal | `97efc4f9592f` | Apache-2.0 | ACCEPTED_KNOWLEDGE_ADAPTATION | 3 |
| arc04.2 | tordanik/OSM2World | `ac4473ce0c10` | MIT | ACCEPTED_REFERENCE_ONLY | 3 |
| arc04.2 | OpenDroneMap/ODM | `57b7e6a41076` | AGPL-3.0 | ACCEPTED_REFERENCE_ONLY | 9 |
| arc04.2 | PDAL/PDAL | `0f3cc5d740d8` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 10 |
| arc04.2 | doyubkim/fluid-engine-dev | `94c300ff5ad8` | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 5 |
| arc04.2 | OSGeo/gdal | `4fa84be0af2f` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 10 |
| arc04.2 | InteractiveComputerGraphics/SPlisHSPlasH | `043c37309472` | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 10 |
| arc04.2 | firelab/farsite | `unavailable` | None/unavailable | REJECTED | 0 |
| arc04.2 | OpenFOAM/OpenFOAM-dev | `15877970ed72` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 6 |
| arc04.2 | NVIDIA/gvdb-voxels | `8fa911ffbfd2` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 6 |
| arc04.2 | DualSPHysics/DualSPHysics | `92c27e03c0fd` | LGPL-2.1 | ACCEPTED_REFERENCE_ONLY | 9 |
| arc04.2 | openalea/openalea | `35d91d22cae8` | None/unavailable | REJECTED | 1 |
| arc04.2 | thunil/mantaflow | `494445143507` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 9 |
| arc04.2 | openalea/plantgl | `d3ce84611e1c` | NOASSERTION | ACCEPTED_KNOWLEDGE_ADAPTATION | 4 |
| arc04.2 | openalea/plantlab | `f91794f666d8` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 3 |
| arc04.2 | jbouny/fft-ocean | `930c09676a7a` | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 2 |
| arc04.2 | openalea/lpy | `7246140fdd94` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 4 |
| arc04.2 | openalea/mtg | `201d483b244c` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 7 |
| arc04.2 | GPUOpen-Effects/FidelityFX-SDK | `unavailable` | None/unavailable | REJECTED | 0 |
| arc04.2 | taichi-dev/taichi_elements | `d19678869a28` | MIT | ACCEPTED_REFERENCE_ONLY | 3 |
| arc04.2 | wave-harmonic/crest | `03cad6837584` | MIT | ACCEPTED_KNOWLEDGE_ADAPTATION | 9 |
| arc04.2 | NOAA-EMC/WW3 | `9fd3c70ae764` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 8 |
| arc04.2 | taichi-dev/taichi | `ba0e81dce559` | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 8 |
| arc04.2 | google/filament | `e617d5e7de69` | Apache-2.0 | ACCEPTED_REFERENCE_ONLY | 4 |
| arc04.2 | adventuresincausality/game-development-constitution | `270ab9824808` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 28 |
| arc04.2 | a5c-ai/babysitter | `feb68abe397a` | MIT | ACCEPTED_REFERENCE_ONLY | 22 |
| arc04.2 | mbedward/farsite | `4537d60ab013` | NOASSERTION | ACCEPTED_REFERENCE_ONLY | 2 |
| arc04.2 | GPUOpen-LibrariesAndSDKs/FidelityFX-SDK | `7539ae8b6568` | None/unavailable | ACCEPTED_REFERENCE_ONLY | 9 |
| arc04.2 | InteractiveComputerGraphics/PositionBasedDynamics | `f8bf0670f95d` | MIT | ACCEPTED_REFERENCE_ONLY | 0 |

## Investigation highlights

- **Geospatial and reconstruction**: Cesium for Unreal (WGS84/ECEF/ENU, tiling, optional Cesium ion), GDAL (warping, nodata, CRS), PDAL (point-cloud filters, LiDAR height-above-ground), OSM2World (OSM feature extraction) and OpenDroneMap (split/merge, dense cloud, DEM/DTM) informed the geospatial and photogrammetry specialists. ODM's AGPL-3.0 and OSM's ODbL obligations are recorded as consult-only/attribution requirements.
- **Fluids and ocean**: SPlisHSPlasH (DFSPH/PBF), fluid-engine-dev (stable fluids, PIC/FLIP/APIC), mantaflow, taichi_elements, OpenFOAM-dev and DualSPHysics informed solver selection, stability and budget tables; Crest, fft-ocean and WW3 informed spectral wave state, shoreline fade and sea-state validation. GPL/LGPL/AGPL/CUDA sources were consult-only.
- **Botany and disturbance**: plantgl, plantlab, lpy, mtg, tree-gen, space-colonization experiments and PDAL litree docs informed L-system, space-colonization and multiscale tree graph guidance; farsite (public-domain mirror) plus Mesa/NetLogo concepts informed fire spread and succession models.
- **Weathering, snow, soil and multiscale**: Filament material references, FidelityFX visual-quality concepts, taichi_elements MPM concepts, gvdb-voxels sparse volume hierarchy and wave-1 hydrology references (landlab, pysheds, whitebox-tools, SoilMachine, SimpleHydrology, terrain-erosion-3-ways) informed the remaining specialists.
- **Independent skill discovery**: eight repositories surfaced by independent search were cloned and inspected; outcomes are in EXTERNAL_SKILL_DISCOVERY.md and EXTERNAL_SKILL_SCORECARD.md.
