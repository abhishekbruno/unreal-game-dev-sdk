# Research discovery (ARC 04.2)

ARC 04.2 revisited the mandatory advanced environmental research list, adding a second research wave on top of ARC 04.1 acquisition. The combined manifest pins 56 unique repositories: 28 wave-1 references and 29 wave-2 references including PositionBasedDynamics carried from ARC 03. Wave 2 inspected 194 selected files and 439 skill-tree paths.

## Mandatory coverage themes

- Geospatial world and reconstruction: CesiumGS/cesium-unreal, tordanik/OSM2World, OpenDroneMap/ODM, PDAL/PDAL, OSGeo/gdal.
- Environmental fluid dynamics: doyubkim/fluid-engine-dev, SPlisHSPlasH, OpenFOAM-dev, DualSPHysics, mantaflow, taichi_elements, taichi, gvdb-voxels, NVIDIA/warp.
- Ocean and coastal: wave-harmonic/crest, jbouny/fft-ocean, NOAA-EMC/WW3.
- Computational botany: openalea/plantgl, plantlab, lpy, mtg, openalea/openalea, tree-gen, space-colonization experiments, Leaf reference.
- Soil, hydrology, disturbance and recovery: landlab, pysheds, SoilMachine, SimpleHydrology, whitebox-tools, terrain-erosion-3-ways, mbedward/farsite, Mesa, NetLogo/models, WRF, open-meteo.
- Volumetric atmosphere and scattering: ebruneton/precomputed_atmospheric_scattering, Bruneton Unity port, WRF context, plus native UE 5.8.4 VolumetricCloud/LocalFogVolume/SkyAtmosphere headers verified locally.
- Weathering and visual quality: google/filament, FidelityFX-SDK (moved URL, binary-only), plus material headers.
- Independent skill discovery: eight candidate repositories cloned and inspected.

Two mandatory URLs returned 404 / git exit 128: firelab/farsite was replaced by the public-domain mirror mbedward/farsite, and GPUOpen-Effects/FidelityFX-SDK was re-inspected at GPUOpen-LibrariesAndSDKs/FidelityFX-SDK. This is recorded honestly in the manifest rather than inferred.

All commits, file lists and SHA-256 digests are machine-readable in RESEARCH_MANIFEST.json. Raw checkouts remain in gitignored .local/. No paid service, cloud dependency or production project was used. Additional expenditure: INR 0.
