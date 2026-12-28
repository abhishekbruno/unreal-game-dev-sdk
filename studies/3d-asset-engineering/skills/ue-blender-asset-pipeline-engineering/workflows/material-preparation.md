# Material Preparation Workflow

Prepare Blender materials for Unreal 5.8.4 export.

## Prerequisites

- Material policy defined in asset spec (Principled BSDF, max slots, texture max res)
- Materials authored in Blender

## Steps

1. **Convert all shaders to Principled BSDF** — procedural shaders baked to image textures.
2. **Set texture color spaces** — sRGB for color (base color, emissive); Non-Color for data (normal, roughness, metallic, AO, ORM).
3. **Name textures** — `[AssetName]_[MapType]_[Resolution]` (e.g. `SM_Chair_BaseColor_2048.png`).
4. **Limit material slots** — within `material_policy.max_slots`.
5. **Run `scripts/validate_materials.py`** — Principled BSDF check, texture refs, slot count, color spaces.
6. **Export** with `embed_textures=True, path_mode='COPY'` (FBX) via `scripts/export_asset.py`.
7. **Verify in Unreal** — materials assigned, textures loaded, Principled BSDF → Unreal Material mapping.
8. **Record validation report**.

## Map types

| Blender socket | Unreal equivalent | Color space |
|---------------|-------------------|-------------|
| Base Color | Base Color | sRGB |
| Normal | Normal | Non-Color |
| Roughness | Roughness | Non-Color |
| Metallic | Metallic | Non-Color |
| Ambient Occlusion | Ambient Occlusion | Non-Color |
| Emission | Emissive | sRGB |

## NOT VERIFIED

Blender not installed. Material preparation NOT VERIFIED until Blender is installed.
