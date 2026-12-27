# Tree and plant authoring pipeline

1. **Species brief**: choose species archetype(s), mature height/trunk/crown, leaf type, target triangle/card budgets, number of unique variants and LODs; fill `templates/species-profile.json`.
2. **Offline skeleton**: run `python scripts/tree_skeleton.py profiles/broadleaf_oak.json --seed 17 --out .local/oak.json`; validate against `schemas/tree-skeleton.schema.json`; check digest determinism by running twice.
3. **Mesh build (offline/editor)**: sweep tapered tubes along edges, add leaf cards/clusters at leaf anchors; bake vertex colours (branch level/AO/phase) and UVs. Create LODs (LOD0-2 + billboard/impostor) with budget-aware twig collapse. This requires offline Blender/scripting or an operator-approved Unreal Geometry Script session; do not generate runtime mesh assets in shipping.
4. **Static Mesh/Nanite**: import as Static Mesh (`.uasset` created only in editor). Use Nanite for hero static trees only if triangle budget warrants; mass forest uses LODs + HLOD.
5. **PCG/biome scatter**: hand mesh variants/scale ranges to PCG graph/ISMs; sample slope/altitude/moisture masks from `ue-biome-ecosystem-engineering`; use stable seeds per cell; support bush/shrub/rock layers.
6. **Wind/animation**: encode branch level/height/stiffness in vertex colour/UV; WPO driven by shared wind MPC from `ue-environmental-wind`; keep WPO off beyond visible distance.
7. **Disturbance/recovery variants**: dead snags, bare trunks, partial crowns, pioneer shrubs; PCG swaps variants based on disturbance stage.
8. **Render/verify**: near/mid/far silhouettes vs reference species; inspect twig aliasing, leaf card overlap, LOD pops, species readability; capture with `ue-environmental-visual-assessment`.
9. **Profile**: record foliage triangle/draw calls/overdraw/frame cost on RTX 2050; tune card sizes/dev/instance counts; report actual measurements.
