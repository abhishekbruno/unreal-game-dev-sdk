# Asset Naming Conventions

Unreal Engine naming conventions for Blender-authored assets.

## Prefixes

| Prefix | Asset type | Requirements |
|--------|-----------|--------------|
| `SM_` | Static mesh render geometry | Applied transforms, manifold, UVs |
| `SK_` | Skeletal mesh | Armature + skin weights, ≤4 bones/vertex |
| `UCX_` | Convex hull collision | Closed, outward-wound, one hull per object |
| `UBX_` | Box collision | Local-axis, uniform scale |
| `USP_` | Sphere collision | Spherical vertex distribution |
| `UCP_` | Capsule collision | Cylinder + hemispherical ends |
| `UM_` | Material | Principled BSDF, texture slots |
| `AN_` | Animation | Baked actions |
| `TX_` | Texture | PNG, power-of-two or Unreal-compatible |

## Naming rules

- Collider name matches render mesh exactly: `SM_Chair` → `UCX_SM_Chair_01`, `_02`, etc.
- For `GEO-` prefixed render meshes, derive collider name from actual render mesh name; do not rename render mesh.
- LOD meshes share the base name with LOD suffix embedded in FBX.
- ASCII filenames only (OBJ won't import elsewhere with non-ASCII).
- No spaces; use underscores.

## Example

```
SM_Chair_01.fbx         # render mesh
UCX_SM_Chair_01_01      # collision hull 1
UCX_SM_Chair_01_02      # collision hull 2
UM_Chair_Material       # material
TX_Chair_BaseColor_2048.png
TX_Chair_Normal_2048.png
```

## NOT VERIFIED

Naming validated in templates/tests only; Unreal import validation not reachable headless.
