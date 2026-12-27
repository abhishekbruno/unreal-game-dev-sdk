---
name: ue-computational-botany
description: "Generate deterministic tree and plant architecture for Unreal Engine 5.8 with L-systems, space colonization and botanical constraints, then hand off branch/leaf data to native meshes, PCG scatter and foliage systems."
---

# Computational Botany

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Plant architecture specialist: species-driven branching, L-systems, space colonization, phyllotaxis, taper and leaf placement; deterministic offline skeletons for native assets.
- **Capability IDs:** `computational-botany-authoring` (knowledge-only); overlaps `procedural-mesh-authoring`, `pcg-graph-design`, `biome-ecosystem-native-authoring`; coordinates with `ue-procedural-mesh-engineering` for mesh bake.
- **Execution Route:** offline Python/Rust-style reference skeleton generation (stdlib template) → native Geometry Script/Static Mesh → PCG/Foliage scatter.
- **Offline Maturity:** L2 knowledge + L3 deterministic offline script test; L5 native asset/visual certification only from recorded fixtures.
- **Coordinates with:** `ue-biome-ecosystem-engineering` (where/what to plant), `ue-procedural-generation` (PCG scatter), `ue-environmental-wind` (sway/hierarchy), `ue-environmental-disturbance-recovery` (regrowth variants), `ue-photogrammetry-terrain-reconstruction` (LiDAR tree masks), `ue-landscape-and-foliage` (species and LOD profiles), `ue-environmental-simulation-profiling` (foliage cost).

## Activation Conditions

Activate for: procedural trees, branching structure, plant architecture, L-systems, space colonization, leaf placement, tree skeletons, branch taper, canopy structure, botanical realism, conifer/palm/shrub variants, tree LOD planning. Do not activate for landscape scatter policy alone (use biome/PCG), wind animation alone (use `ue-environmental-wind`), or terrain/erosion.

## Required Inputs

1. Species profile or reference: deciduous, conifer, palm, shrub, vine, fern; mature height, crown radius, trunk diameter, branch levels, leaf type (broadleaf, needle, frond, card).
2. Growth rules: apical dominance, branching angles, length ratios, gravitropism/phototropism, phyllotaxis, self-pruning of shaded branches.
3. Determinism: explicit seed and generation order; target LOD and triangle budgets; material/leaf atlas constraints.
4. Pipeline context: offline JSON skeleton or directly into Geometry Script; Unreal target (Nanite vs LODs, ISM/HISM, PCG scatter); RTX 2050 4 GB budget.

## Principles

- **Species first, noise second.** Form comes from a small set of botanical rules: apical dominance, branching angle by level, length decay, taper, gravitropism, phototropism and phyllotaxis. Random jitter perturbs these rules; it does not replace them.
- **Branch hierarchy and taper.** Child branch radius derives from the parent (da Vinci / pipe-model idea: sum of child cross-sections ≈ parent cross-section), giving natural taper and buttressed bases. Abrupt radius steps or constant-radius cylinders read as pipes.
- **Light-seeking and self-avoidance.** Space colonization grows toward attraction points in the crown volume while avoiding existing branches and the trunk. This produces asymmetric, light-competition crowns; pure fractal recursion produces visible self-similarity.
- **L-systems for rule-structured plants.** Use parametric L-systems when branching follows repeatable grammar (ferns, grasses, conifers, palm fronds). Use space colonization when the crown needs irregular competition-driven form. Combine (L-system trunk + colonization branches) for hero trees.
- **Phyllotaxis and leaf placement.** Leaves/branchlets emerge at the golden angle (~137.5°) along shoots; leaf size scales with light exposure and terminal position. Leaves are cards or clusters, not spheres, and their normals are bent for a soft canopy.
- **LOD is part of the design.** Build branch levels with LOD in mind: LOD0 full branches and leaf cards, LOD1 fewer cards/collapsed twigs, LOD2 merged canopy cards, LOD3 billboard/impostor. Budgets must be decided before generating.
- **Determinism.** Random streams are seeded per tree and per level so regenerating with the same seed yields identical topology and bounds; different seeds vary silhouette while preserving species traits.

## Algorithm Selection

| Need | Algorithm | Notes |
| --- | --- | --- |
| Repeatable structured plant (fern, palm, conifer, grass) | Parametric L-system / grammar with stochastic weights | Compact rules; easy LOD by iteration depth; watch exponential growth |
| Irregular broadleaf crown with light competition | Space colonization (attraction points + influence radius + kill distance) | Needs crown volume/attractor budget; slower; best for hero/variants offline |
| Fast runtime/variant generation | Recursive branching with species rules | Deterministic, cheap; add noise asymmetry to avoid fractal look |
| Photo/LiDAR-derived real trees | Reconstruct from point cloud (PDAL litree segmentation + skeletonization) | Use `ue-photogrammetry-terrain-reconstruction`; respect site licenses |
| Engine mesh baking | JSON skeleton → `UDynamicMesh`/Geometry Script or Blender procedural | Keep offline generation separate from `.uasset` creation |

## Native Unreal 5.8.4 Workflow

1. Author species profiles as JSON (see `templates/species-profile.json`): height, trunk diameter, levels, branch count/angles/ratio, tropism, leaf card size, LOD budgets.
2. Generate deterministic skeleton with `scripts/tree_skeleton.py` (space colonization + taper + leaf anchors) → validated JSON against `schemas/tree-skeleton.schema.json`. Record seed and SHA-256 digest.
3. Convert skeleton to meshes offline (Python/Blender/Geometry Script): tapered tubes for branches (6–10 sides near trunk, 4–6 for twigs), leaf cards at anchors with atlas UVs; bake vertex colours for branch level/AO/leaf tint. Native Geometry Script libraries (`AppendBuffersToMesh`, `CreateNewStaticMeshAssetFromMesh`) create the `.uasset` only inside an operator-approved editor session.
4. Create LODs (impostor/billboard plus reduced cards) and collision capsule for trunk only. For hero static trees consider Nanite; for many scattered trees prefer LOD chain + HLOD.
5. Scatter via `ue-procedural-generation`: PCG points sample slope/altitude/moisture masks from `ue-biome-ecosystem-engineering`; vary mesh/rotation/scale using stable point IDs; place via `UInstancedStaticMeshComponent` / `UHierarchicalInstancedStaticMeshComponent` or `UFoliageInstancedStaticMeshComponent` (verified hierarchy in UE 5.8.4).
6. Expose wind data: branch level, height, phase per tree via vertex colour/UV; `ue-environmental-wind` multiplies by shared wind MPC. Keep WPO disabled beyond the distance where it is imperceptible.
7. Render silhouettes at near/mid/far distances and compare against species reference; inspect twig/card aliasing and canopy density.

## Key Parameters and Starting Ranges

| Parameter | Broadleaf | Conifer | Palm | Shrub |
| --- | --- | --- | --- | --- |
| Mature height | 8–25 m | 10–35 m | 4–15 m | 0.5–3 m |
| Trunk base radius | 0.2–0.6 m | 0.15–0.4 m | 0.15–0.3 m | multi-stem |
| Branch levels | 4–6 | 3–5 (whorls) | fronds from crown | 2–3 |
| Child/parent length ratio | 0.55–0.8 | 0.4–0.65 | 0.7–0.9 | 0.5–0.7 |
| Branch angle | 25–55° | 65–90° (drooping) | 30–70° | 20–45° |
| Taper exponent | 2.0–2.6 | 2.0–2.5 | 1.6–2.2 | 1.5–2.0 |
| Colonization attractors | 300–1500 | 200–800 | n/a | 100–400 |
| Leaf card count (LOD0 / LOD1) | 80–400 / 20–80 | 150–600 / 40–120 | 12–40 / 4–12 | 20–80 / 6–20 |
| Triangle budget LOD0/LOD1/LOD2 | 12–25k / 4–8k / 0.8–2k | 10–20k / 3–7k / 0.6–1.5k | 6–12k / 2–4k / 0.5–1k | 1–4k / 0.4–1.5k / card |

## Realism Standards

- Branch junctions flow continuously with plausible taper; no floating branches, wild intersecting limbs, or identical twin branches.
- Crown asymmetry responds to light and species; conifers show whorled/drooping character; palms have arching fronds and clean trunks; shrubs branch from the base.
- Leaves cluster at terminal shoots and light-exposed zones; canopy silhouette reads as foliage, not a sphere of cards.
- Bark/leaf materials are consistent with UV mapping; no stretched textures on branch tubes; leaf cards use alpha-tested/clipped geometry without halo artefacts.
- Distance views hold silhouette and value; LOD transitions are not obvious pops.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Trees look like fractals / mirrored | Recursive branching with no asymmetry or competition | Add per-level random angle/length jitter and space colonization or crown asymmetry |
| Needle/pine tree looks like broadleaf | Wrong branching angle/whorl and leaf card setup | Use drooping whorled branches, needle cards, narrower crown profile |
| Twigs vanish or explode in brightness at distance | Thin geometry aliasing / LODs mismatch | Enforce minimum twig thickness per LOD, fade to merged cards/impostor, match normals |
| Excellent hero tree destroys frame rate | High-poly unique trees repeated many times | Limit unique variants (8–15), use LOD/HLOD and instancing; Nanite only for static hero |
| Identical trees everywhere | One seed/variation reused | Generate variation seeds and scale/rotation variation; keep species silhouette consistent |
| Leaves look like solid blobs | Cards too large, normals flat, no alpha clip | Reduce card size, bend canopy normals, enable masked/cutout foliage shading |
| Collision snags or floats | Capsule offset or wrong origin | Author origin at trunk base; capsule covers trunk only; verify ground snapping |

## Performance and Hardware Notes

- RTX 2050 4 GB: foliage overdraw and WPO are primary costs. Keep material instruction count low, avoid full subsurface/translucency on mass foliage, use two-sided foliage shading where appropriate, reduce card overlap.
- Generate 8–20 species variants with 3–4 LODs; rely on HISM/ISM/PCG instancing; use HLOD/billboard meshes for distant forest; disable shadows on small/leaf-only elements at distance.
- Offline generation avoids runtime mesh building; never generate tree meshes at runtime in shipping.
- Profile per-species triangle counts, draw calls and overdraw with `ue-environmental-simulation-profiling`.

## Verification

1. Run the offline skeleton script for each species profile with fixed seeds; assert schema validity, determinism (same SHA-256), bounded coordinates, parent-before-child ordering, taper monotonic.
2. Mesh checks: watertight-ish branch tubes, UV coverage, triangle counts per LOD, correct bounds and origin; no NaN vertices.
3. Native/rendered checks: spawn or import a small set in a disposable scene; capture near/mid/far silhouettes under neutral and storm light; inspect LOD transitions and leaf alpha.
4. Scatter checks (with biome/PCG): stable point IDs, density, slope/altitude constraints; reload persistence.
5. Record seeds, profiles, budgets and captures.

## Provenance and Licensing

Research references: openalea/lpy and openalea/plantgl and openalea/mtg (L-systems and plant architecture concepts; LPy README states CeCILL/GPL-compatible, PlantGL/mtg CeCILL-C), friggog/tree-gen (GPL-3.0, conceptual reference only; no code adapted), jasonwebb/2d-space-colonization-experiments (CC BY-NC-SA 4.0, conceptual reference only), SamG-Coder/Leaf (unverified licence; rejected for any adaptation), PDAL `filters.litree` documentation (BSD-3-Clause) for LiDAR tree segmentation, ue-niagara/unreal-pcg guidance from Game Development Constitution (CC BY 4.0). No upstream code or text copied. See [references/botany-algorithms.md](references/botany-algorithms.md), [references/provenance-and-licenses.md](references/provenance-and-licenses.md), and [workflows/tree-authoring-pipeline.md](workflows/tree-authoring-pipeline.md).
