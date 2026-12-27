# Provenance and licenses

- SDK-authored original guidance, templates and script (`tree_skeleton.py`, `species-profile.json`, schema).
- Conceptual references (no code or text copied):
  - openalea/openalea, openalea/lpy (README only; LPy README states CeCILL/GPL-compatible licence), openalea/mtg (CeCILL-C), openalea/plantgl and plantlab (CeCILL-C): L-systems, MTG plant architecture and geometry concepts.
  - friggog/tree-gen (GPL-3.0): procedural tree generation concept reference only; no code used.
  - jasonwebb/2d-space-colonization-experiments (CC BY-NC-SA 4.0): space colonization concept reference only; non-commercial licence noted, no assets/code copied.
  - PDAL `filters.litree` docs (BSD-3-Clause): LiDAR tree segmentation context.
  - Game Development Constitution PCG/Unreal notes (CC BY 4.0): PCG context reference.
- Native API notes verified in UE 5.8.4: `FoliageInstancedStaticMeshComponent.h` (inherits `UHierarchicalInstancedStaticMeshComponent`), `InstancedStaticMeshComponent.h`, `PCGComponent.h` (PCG generation triggers/events), `LandscapeProxy.h` (landscape material reference). Geometry Script / Static Mesh APIs can be used only within an approved editor session.
- No third-party textures, models or code included.
