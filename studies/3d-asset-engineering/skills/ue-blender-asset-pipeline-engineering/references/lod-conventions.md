# LOD Generation Conventions

Level of detail generation for Unreal Engine 5.8.4 static and skeletal meshes.

## LOD policy fields

| Field | Description | Example |
|-------|-------------|---------|
| `count` | Number of LOD levels including LOD 0 | `4` |
| `screen_sizes` | Screen size thresholds per LOD | `[0.5, 0.25, 0.1, 0.05]` |
| `deviation` | Max deviation from base mesh | `0.01` |

## Generation method

- Generate LODs from LOD 0 (base mesh) using decimate (collapse) modifier.
- Apply transforms before generating LODs.
- Preserve UVs and materials across LODs.
- Verify screen-size thresholds in Unreal after import.
- LOD 0 must be the highest-detail mesh.

## Unreal import

Set `generate_lods: false` in Unreal import settings when Blender-generated LODs are used. Unreal will use the LODs embedded in the FBX.

## Validation

- LOD count matches policy
- Screen sizes decreasing (LOD 0 > LOD 1 > ...)
- Each LOD has valid manifold mesh
- Materials preserved across LODs
- No LOD exceeds polycount budget

## NOT VERIFIED

Blender not installed; LOD generation and Unreal LOD validation cannot be live-tested.
