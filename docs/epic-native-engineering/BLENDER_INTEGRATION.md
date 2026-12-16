# Blender 4.5.9 LTS & BlenderTools Integration

## Extracted & Audited References (`EPIC-R02` BlenderTools `MIT`, `R015` CC Blender, `R017` Asset Validator)

- `R014` `BlenderTools-main.zip` (`MIT`, Copyright (c) 2020 - 2024 Epic Games, Inc.) provides `send2ue/` and `ue2rigify/` reference patterns.
- Original SDK adapters:
  - `unreal/Python/character_sdk/blender_character_rig.py` — Builds an 18-bone Mannequin armature, Smart-UV proxy mesh, 6 ARKit shape keys (`JawOpen`, `MouthClose`, `MouthFunnel`, `EyeBlinkLeft`, `EyeBlinkRight`, `BrowInnerUp`), walk/lip-sync animation, and exports binary Kaydara FBX v`7400` + glTF v`2` GLB.
  - `unreal/Python/character_sdk/blender_tools_adapter.py` — Stages transfers with Z-up centimeter verification and an explicit **non-overwrite guard** (verified refusing overwrite with exit code `1` unless `--allow-overwrite` is passed).
