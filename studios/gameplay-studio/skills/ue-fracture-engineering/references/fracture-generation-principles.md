# Fracture Generation Principles

## Voronoi fracture fundamentals

Voronoi fracture partitions a volume by seeding points and cutting space into cells (each cell = one fragment). Quality drivers:

- **Seed distribution:** uniform seeds give regular, artificial-looking cells. Real fracture is graded: seed density ∝ expected strain (high near impact, low far away). A practical field: `density(p) = base * (1 + k * exp(-d(p, impact) / r))`.
- **Cell size vs distance:** pieces near the impact are small; pieces far away are large (or the region stays dormant/unfractured). This single rule reads as "believable" across materials.
- **Anisotropy:** scale the Voronoi metric per material direction. Wood: stretch cells 3–8x along grain. Brick: stretch along courses. Glass: isotropic but fine.
- **Angular vs smooth cells:** stone/ice want angular (low seed count, convex hulls); glass wants finer, sharper cells; concrete wants irregular chunky cells (jittered seeds + relaxed positions).
- **Relaxation:** one or two Lloyd/Centroid relaxation passes remove needle-thin slivers that explode in the solver. Reject fragments below a minimum volume (they cost solver time and look like noise).

## Cut-based (planar) fracture

Planar cuts produce straight splits that read correctly for:

- wood: splits along grain (cut planes parallel to grain, slightly curved);
- brick/masonry: along mortar courses;
- steel: tear lines at stress concentrations (short, angled cuts);
- pre-weakened props: designed break lines (crash-safe glass, snap-off debris).

Cuts are cheap and controllable but produce fewer, larger pieces — combine with Voronoi for secondary fragmentation of the cut pieces.

## Hybrid pipelines

1. **Primary pattern** (cut or coarse Voronoi) defines the readable silhouette of failure.
2. **Secondary fragmentation** (fine Voronoi restricted to the impact zone) adds detail where the eye looks.
3. **Dormant backup:** geometry beyond the predicted cascade radius stays a single intact piece until an impact reaches it, then activates (this is the "dormant things" pattern from real-time destruction systems — huge budget saver).

## Material pattern recipes (gameplay-tuned)

- **Glass:** thin plates; radial cracks from impact + concentric rings; shard size ∝ thickness; K_IC ≈ 0.75 MPa√m (low) → catastrophic once initiated. Kernel class `shatter`.
- **Wood:** anisotropic; splinters elongated along grain; connection strength higher across grain than along it; porous → absorbs water → strength changes when wet (`ue-material-physics-engineering`). Kernel class `splinter`.
- **Concrete:** chunky irregular cells; rebar (if modelled) as bonds that stretch before breaking (use strain + internal strain, not instant break); spall = surface layer fragments off first. Kernel class `shatter`/`crack`.
- **Granite/stone:** angular cells, conchoidal curvature approximated by jittered seeds; few large pieces; high K_IC → needs high strain to initiate. Kernel class `crack`.
- **Ice:** crack lines first (thin cut fragments), plates separate on melt/impact; very low friction (0.05–0.1) affects debris sliding. Kernel class `crack`.
- **Metal (ductile):** prefer deformation + few tear cuts over fragmentation; if fragmenting, large pieces with bent (non-planar) cut faces. Kernel class `deform`.

## Budget-aware generation

- Count fragments *before* authoring: predicted active count from `physics_fracture_propagate` + intact dormant count.
- Size histogram target: many small (impact zone), few large (far field); reject the long tail of tiny fragments (< ~2 cm at 100% scale) — they are invisible and expensive.
- Prefer baking: hero fractures can be pre-computed offline (any DCC or the kernel's graph) and imported as static fragment sets; runtime only simulates what the player disturbs.

## Validation loop

1. Generate candidate fracture (native editor/Dataflow or offline).
2. `physics_fracture_propagate` with 2–3 representative impacts → compare dislodged counts/size histogram to intent.
3. `physics_budget_estimate` → fits at tier?
4. Iterate seed density/anisotropy, not fragment count alone (count is the *result*, density/anisotropy are the *controls*).