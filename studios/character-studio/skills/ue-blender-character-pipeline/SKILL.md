---
name: ue-blender-character-pipeline
description: "Build, skin, animate, add ARKit shape keys, and export Kaydara FBX 7400 + GLB characters headless in Blender 4.5.9 LTS for UE 5.8.4."
---

# ue-blender-character-pipeline

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `MIT`
- **Source Provenance:** SDK-ORIGINAL + Blender 4.5.9 LTS verified
- **Capability ID:** `character-blender-rig-export`

## Purpose & Scope
Automate headless skeletal mesh + armature + skin weights + UV unwrap + ARKit shape keys + animation baking in **Blender 4.5.9 LTS** via `unreal/Python/character_sdk/blender_character_rig.py`.

## Command
`blender --background --python unreal/Python/character_sdk/blender_character_rig.py -- --out-dir <dir> [--curves lipsync_curves.json]`
Validate output immediately using `uesdk assets validate --path <SKM.fbx>` and `uesdk assets inspect --path <SKM.glb>`.
