# SDF Modeling and Resolution Standards

## Units and coordinate conventions

- All kernel coordinates, radii and bounds are **metres**.
- `cylinder` and `torus` axes are Z in kernel space; rotate or translate the final mesh natively if another axis is needed.
- `iso` default `0.0`; field values `< iso` are solid. Moving `iso` positive grows the solid, negative shrinks it (snapped to grid resolution).

## Resolution and cost guide

| Resolution per axis | Voxels sampled (approx.) | Best use | Notes |
| --- | --- | --- | --- |
| `16-24` | 5k-16k | Shape/blockout iteration, distant LODs | Faceted silhouette; fast and small JSON |
| `32-48` | 36k-125k | Final blockout for medium props, furniture bases, carved ornaments | Balance of detail and file size |
| `64` | 262k | Hero silhouette or fine cavities | Check output triangle count and JSON size before shipping |
| `80-96` | 531k-912k | Small bounds / single high-detail part | Avoid on large bounds on 16 GB RAM; JSON handoff can be tens of MB |

Cost scales with `resolution_x * resolution_y * resolution_z`; triangle output scales roughly with surface area / voxel_size^2. Tight bounds are the cheapest optimization.

## Feature-size rules

- A feature should span at least 2 voxels to survive extraction reliably; 3+ for clean cavities. Voxel size = `(max - min) / resolution`.
- A subtraction cutter should overlap the base cleanly; grazing cuts at the surface create ragged boundaries.
- For thin shells (ornaments, walls), either model as a solid with thickness >= 2 voxels or use a mesh shell operation natively after extraction.
- A union of separate primitives gives separate closed shells only when they do not touch; that is valid for multi-part props but check `connected_components`.

## CSG recipe patterns

| Shape | Recipe |
| --- | --- |
| Rounded stone block | Box union with small spheres/cylinders at corners; extract at moderate resolution; bevel natively |
| Carved wall panel | Box base intersect bounding slab, subtract inset panels and ornament pockets |
| Hollow vessel | Outer revolve/sphere cluster subtract inner sphere/cylinder sharing center |
| Archway | Box wall subtract cylinder + box below spring line; union with side pylons |
| Pipe / donut | Torus; subtract inner torus or cylinder for hollow |
| Low-poly crystal cluster | Union of elongated boxes/cylinders rotated via repeated `translate` groups (no rotate node: bake orientation into primitives or post-rotate natively) |
| Hard-surface prop base | Union of boxes/cylinders, subtract slots; finish with native bevels for crisp mechanical edges |

## Quality checks after extraction

1. `inspection.closed`, `watertight`, `outward_orientation == true`.
2. `inspection.boundary_edges == 0`; if not, expand bounds or raise resolution.
3. `inspection.connected_components` matches intended part count.
4. `inspection.signed_volume` compared with analytic primitive volume estimate for gross errors.
5. `triangle_count` and response size acceptable for downstream `.uasset` import and memory budget.
6. Re-run same request to confirm deterministic mesh (byte/field equality is expected).

## Native polish sequence

- For hard-surface: after append, bevel selected edges natively; SDF creases are sharp by default.
- For organic/soft forms: native `ApplyMeshSolidify` or `ApplyMeshMorphology` can smooth/offset, but can also erase small details; compare before/after bounds and volume.
- Recompute normals and generate UVs after all geometry edits.
- For lightmaps, make UV1 non-overlapping with padding; SDF mesh has no UVs.
