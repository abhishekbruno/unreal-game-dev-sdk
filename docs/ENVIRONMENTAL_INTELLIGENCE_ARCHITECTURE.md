# Environmental Intelligence Architecture (SDK V2.2)

## Purpose
Upgrade **World Studio** from primitive blockout placement to reference-driven, structurally believable Unreal Engine 5.8+ environment construction.

## Core Design Pillars
1. **Ten-Point Art Direction Contract:** Every environment begins with a structured specification covering artistic direction (realistic, photorealistic, stylized, historical, urban, industrial, military, natural, fantasy, sci-fi, archviz, open-world), architectural language, context, real-world scale, geometry budget, material palette, lighting direction, environmental storytelling, GPU budget, and visual acceptance criteria.
2. **Four-Tier Detail Hierarchy:**
   - **Primary:** Macro massing, silhouettes, room proportions, sightlines, and functional circulation.
   - **Secondary:** Structural I-beams, ceiling trusses, door frames, machinery housings, flanged pipes, staircases, and grated walkways.
   - **Tertiary:** Bolts, rivets, weld seams, mounting brackets, cable conduits, louvered vents, decals, and signage.
   - **Micro:** Normal-mapped grain, brushed anisotropy, fine scratches, dust, and surface corrosion.
3. **Procedural & Native Geometry Tooling:**
   - Reusable `SDKVisualCore` C++ `UProceduralMeshComponent` structural builders (`ASDKStructuralBeam`, `ASDKPipeAssembly`, `ASDKGratedWalkway`, `ASDKIndustrialDoorActor`, `ASDKVentAssembly`, `ASDKStairAssembly`) generating beveled edges, world-scale UVs, analytical tangents, and collision without stretching materials.
   - Support for Unreal Modeling Tools, Geometry Scripting, Dynamic Meshes, Unreal Python, and Blender (when installed) with strict bridge ownership tracking (`SDK_MANAGED` tags) so user-authored actors are never deleted by broad scene-clearing calls.
