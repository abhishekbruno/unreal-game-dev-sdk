# Procedural Detail and Optimization Standards

## Scale and proportions (metres in specs, cm in Unreal)

| Element | Typical dimension | Notes |
| --- | --- | --- |
| Table height | 0.72-0.78 m | Seat height 0.42-0.48 m |
| Chair seat | 0.42-0.50 m wide, 0.45-0.50 m high | Back top 0.85-1.0 m |
| Door clear opening | 0.9-1.2 m wide, 2.1-2.4 m high | Frame/jamb adds 0.05-0.15 m |
| Baseboard | 0.10-0.20 m high, 0.015-0.03 m thick | Keep top chamfer/bevel 2-5 mm |
| Crown molding | 0.08-0.20 m projection | Profile is swept, not boxed |
| Handrail | 0.04-0.06 m diameter, 0.9-1.0 m height | Sweep with bends; add collars at joints |
| Column radius | 0.15-0.35 m | Base/capital proportions from order; min detailed flute 1 cm |
| Baluster spacing | <= 0.12 m clear gap | Safety/visual rhythm; instance repeated units |
| Ornament relief | 0.005-0.03 m | Below 5 mm relies on normal maps |

## Bevel and edge treatment

- Use bevels where specular highlights reveal edges: table tops, chairs, panels, moldings, metal trims, stone corners.
- Practical bevel widths at game scale: 2-8 mm for furniture joinery, 5-20 mm for stone/plaster architecture, 1-3 mm for thin metal trim. Scale with asset size, not a fixed constant.
- Add a bevel only on silhouette-relevant edges for LOD1; skip on LOD2 unless the edge defines the silhouette.
- Sharp 90-degree bevels read as machined; rounded 3+ segment bevels read as worn/soft. Keep segments <= 3 per edge.

## Furniture and ornament authoring patterns

1. **Frame-and-panel:** box/rail frame + recessed panel; recess by inset extrusion or cut. Join at flush intersections; don't leave coplanar overlapping faces (z-fighting).
2. **Turned parts:** revolve a profile with base, cove, bead, shaft and cap; reuse mesh instances for repeated balusters/legs.
3. **Carved ornament:** silhouette polygon or closed spline -> extrude -> bevel outer edges -> boolean subtract recesses. Keep relief under 3 cm.
4. **Moldings:** 2D closed profile swept along wall run; generate corner pieces separately or miter with boolean/plane cut.
5. **Soft furniture (sofa, cushion):** author rounded box base with bevel + slight sag or use sculpt/remesh; add wrinkles via normal maps rather than dense geometry.
6. **Realistic wear:** edge bevels, slight asymmetry, seams and fasteners as instances/decals; keep collision simple.

## Performance budget for RTX 2050 4 GB / 16 GB RAM

- Define a triangle budget per prop class before authoring; e.g. micro prop 0.5-2k, furniture 3-15k, hero ornament 15-50k, modular building bay 2-8k. These are starting points, not hard engine limits.
- One material slot per prop where possible; use trim sheets/atlases across a kit to reduce draw calls.
- Nanite: enable only for dense static hero meshes where overdraw and disk size are acceptable; keep small/repeated props as conventional LODs to save memory.
- Prefer instancing/HISM for repeated furniture/balusters. Do not unique-mesh every screw or trim segment.
- Keep Texture memory under ~2.5-3 GB in active scenes so 4 GB VRAM leaves room for render targets and editor overhead.

## Geometry validation loop

```text
spec JSON -> native Geometry Script author -> inspect (kernel or editor) -> repair -> bevel
-> UV -> normals -> LOD/Nanite decision -> save uasset -> readback -> record evidence
```

Required evidence fields: spec hash, input parameters, triangle/vertex counts, bounds in cm, material slots, UV channels, collision policy, LOD count, asset path, readback timestamp, and whether Nanite is enabled.

## Common mistakes

| Mistake | Consequence | Prevention |
| --- | --- | --- |
| Authoring in metres in Geometry Script | 100x too small props | Specs in metres, convert once at API boundary |
| Booleaning open or non-manifold meshes | Missing faces / broken solids | Repair inputs; verify closed/watertight |
| Leaving coplanar overlapping boxes | Z-fighting and lightmap artifacts | Offset, weld, or boolean; remove hidden interior faces |
| Applying bevel before cutting openings | Bevels destroyed/intersect at cut | Cut first, repair, then bevel relevant edges |
| Bake normals before final bevel/LOD | Wrong shading | Recompute after final topology |
| Dynamic runtime mesh used for saved props | No asset, collision/nanite unavailable | Use Geometry Script asset creation for authored content |
