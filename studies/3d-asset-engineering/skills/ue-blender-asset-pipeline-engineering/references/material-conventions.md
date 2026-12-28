# Material Preparation Conventions

Material preparation for Blender-to-Unreal 5.8.4 pipeline.

## Shader policy

Use **Principled BSDF** only. Procedural shaders are dropped or simplified in glTF/FBX export. Bake procedural shaders to image textures before export.

## Texture settings

| Setting | Recommended value |
|---------|-------------------|
| `texture_max_res` | `2048` |
| `texture_format` | `PNG` |
| `color_space` | `sRGB` for color (base color, emissive); `Non-Color` for data (normal, roughness, metallic, AO, ORM) |
| `embed_textures` | `true` (FBX) |

## Texture naming convention

`[AssetName]_[MapType]_[Resolution]` — e.g. `SM_Chair_BaseColor_2048.png`, `SM_Chair_Normal_2048.png`.

## Map types

| Map | Blender socket | Unreal equivalent | Color space |
|-----|---------------|-------------------|-------------|
| Base Color | Base Color | Base Color | sRGB |
| Normal | Normal | Normal | Non-Color |
| Roughness | Roughness | Roughness | Non-Color |
| Metallic | Metallic | Metallic | Non-Color |
| Ambient Occlusion | Ambient Occlusion | Ambient Occlusion | Non-Color |
| Emissive | Emission | Emissive | sRGB |
| ORM | — | ORM (packed) | Non-Color |

## Material slots

Max 8 slots per asset (adjustable in asset spec). One material per slot; no multi-material per face unless required.

## Validation (`scripts/validate_materials.py`)

- All materials use Principled BSDF
- Texture references exist and are loadable
- Material slot count within budget
- Color space set correctly per map type
- No missing image textures

## NOT VERIFIED

Blender not installed; material baking and Unreal material validation cannot be live-tested.
