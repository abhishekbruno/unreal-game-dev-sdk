# Collision Conventions

Unreal custom collision hull naming and validation rules.

## Prefixes & shape requirements

| Prefix | Required shape | Notes |
|--------|----------------|-------|
| `UCX_` | One closed, outward-wound convex hull | General-purpose; use for shapes outside primitive constraints |
| `UBX_` | Rectangular box, local-axis, uniform scale | Not deformed geometry |
| `USP_` | Sphere | Vertices equidistant from center; not ellipsoid |
| `UCP_` | Cylinder with hemispherical ends | Not cylinder with flat caps |

## Naming

Collider name must match the render mesh name exactly:
`SM_Chair` → `UCX_SM_Chair_01`, `UCX_SM_Chair_02`, etc.
For `GEO-` prefixed render meshes, derive the collider name from the actual render mesh name; do not rename the render mesh.

## Rules

- One render mesh per collision FBX (per helper constraint).
- Collider and render object must be separate objects.
- Box/sphere collision is unsuitable for non-uniformly scaled render objects; use `UCX_`.
- Use several simple hulls for concave props (one hull around a table blocks the space underneath).
- Derive positions from geometry, not hand-entered guesses.
- A face-plane convexity test alone accepts open or empty meshes; it is not an export gate.

## Validation (`scripts/prepare_collision.py` / `scripts/validate_mesh.py`)

- Mesh type check
- Empty collider rejection
- Unknown prefix rejection
- Primitive uniform-scale + no-shear check
- UBX: eight-vertex local-axis box
- USP: spherical vertex distribution
- UCP: cylinder + hemispherical ends
- Closed manifold surface with consistent winding
- One connected component per collider
- Nonzero volume and outward winding
- No degenerate or non-planar faces
- Convex surface (no inward faces)

## NOT VERIFIED

Blender not installed; collision hull generation and Unreal import validation cannot be live-tested.
