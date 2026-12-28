# Collision Preparation Workflow

Generate custom collision hulls for a render mesh in Blender.

## Prerequisites

- `SM_*`-prefixed render mesh authored with applied transforms
- Collision policy defined in asset spec (`UCX_`, `UBX_`, `USP_`, or `UCP_`)

## Steps

1. **Duplicate render mesh** for each collision hull.
2. **Name hulls** `UCX_<RenderName>_01`, `_02`, etc. (match render mesh exactly).
3. **Simplify geometry** — decimate or primitive authoring per collision type:
   - `UCX_`: convex hull, closed, outward-wound
   - `UBX_`: 8-vertex box, local-axis, uniform scale
   - `USP_`: sphere, equidistant vertices
   - `UCP_`: cylinder + hemispherical ends
4. **Apply transforms** on each hull.
5. **Run `scripts/prepare_collision.py`** — validate naming, closedness, winding, volume, convexity, scale/shear.
6. **Fix failures** — regenerate hull; do not repair invalid geometry (helper rejects rather than repairs).
7. **Export collision FBX** — one render mesh + checked colliders via `scripts/export_asset.py` or `export_collision_fbx` helper.

## Rules

- Collider and render object must be separate objects.
- Box/sphere unsuitable for non-uniformly scaled render objects; use `UCX_`.
- Use several simple hulls for concave props.
- Derive positions from geometry, not hand-entered guesses.
- A face-plane convexity test alone is not an export gate.

## NOT VERIFIED

Blender not installed. Collision hull generation NOT VERIFIED until Blender is installed.
