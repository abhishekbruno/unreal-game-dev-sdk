# Botany algorithms and parameters

## L-systems

- Alphabet symbols: `F`/`f` draw forward without/with drawing, `+`/`-` turn, `&`/`^` pitch, `/`/`\` roll, `[` push state, `]` pop state, `!` reduce thickness, `A/B` non-terminals with production rules.
- Parametric L-systems attach length/radius/angle parameters and stochastic rules weighted by probabilities; deterministic if seeded and iterated in fixed order.
- Iteration count grows exponentially for branching rules; cap total segments or use LOD by iteration depth (e.g., 5-8 for trees, 3-5 for shrubs/ferns).
- Good for ferns, grasses, palms, conifers with whorls, vines; combine with environment (light, gravity) for realism.

## Space colonization (Runions et al. style)

1. Create tree skeleton with root node(s) and initial trunk.
2. Sample attractor points in crown volume (ellipsoid/dome), density weighted toward light-exposed envelope.
3. Each iteration: for each attractor find nearest tree node within influence radius; if none, skip; otherwise add normalized direction from node to attractor to node's growth vector.
4. For each node with non-zero growth vector, add child node at step distance (clamped direction/jitter), then kill attractors within kill distance of any node.
5. Apply tropisms: gravity (down or droop), phototropism (up/outward), randomness; optionally maintain self-avoidance (influence radius is enough; explicit collision checks optional).
6. Stop when no attractors are influenced or max iterations reached.
- Produces natural light-competition asymmetry; tune attractor count (300-1500 for broadleaf), influence radius (crown radius/3-1/2), kill distance (0.3-1.0 m scaled by tree size), step (0.2-0.6 m).
- Complexity: O(iterations * attractors * nodes) naive; use spatial grid/kd-tree for >1000 attractors. Template uses naive with bounded counts for determinism and speed.

## Taper and topology

- Pipe model / da Vinci: cross-sectional area of parent ≈ sum of children (`r_parent^2 ≈ sum r_child^2`), giving taper and flared bases. Compute radii bottom-up from terminal twigs or top-down with exponent 2.0-2.6.
- Branch levels: trunk (0), primary limbs (1), secondary (2)...; assign by topology or angle; LOD budgets per level.
- Branch junctions: sweep tubes along polylines with rings (6-12 sides trunk, 4-6 twigs); use parallel transport frames to avoid twisting; UV along length with bark texture tiling.

## Phyllotaxis and leaves

- Golden angle ≈ 137.508° between successive leaves/branchlets; alternate/opposite/whorled patterns depending on species.
- Leaf/branchlet density highest at terminal shoots and light-exposed outer crown; interior self-shaded branches thinner/sparser (use light exposure estimate).
- Leaf cards: cross/quads/planes with alpha clip texture; normals bent outward/up for soft canopy lighting; avoid huge cards intersecting geometry; cluster cards into "leaf clusters" for distance LODs.

## Species profiles

- Broadleaf (oak/maple/beech): broad dome, 4-6 levels, branch angle 25-55°, moderate taper, 8-25 m tall, 0.2-0.6 m trunk radius.
- Conifer (spruce/pine/fir): excurrent single leader, whorled branches drooping (65-90° from vertical, i.e. 65-90° below horizontal), conical crown, 10-35 m tall, needle cards.
- Palm: single unbranched trunk, arching fronds from crown, 4-15 m tall, curved frond rachis, large pinnate cards.
- Shrub: multi-stem, 0.5-3 m, 2-3 levels, dense cards near base.
- Dead/snag and fallen log variants needed for disturbance recovery.

## Determinism

- Seed each tree and each level/iteration from a stable hash (seed, tree_id, level); use a simple reproducible PRNG (LCG/splitmix64) in scripts; avoid hash randomization or unordered containers. Verify digest reproducibility in tests.
