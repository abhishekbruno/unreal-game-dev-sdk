# Human Motion Capture, Cleanup & Interchange Pipeline

## Unified Intermediate Motion Schema (`v1.0.0`)

Formalized in:
- Schema: `registry/schemas/character_motion_v1.schema.json`
- Rust Contract: `crates/sdk-assets/src/character.rs` (`CharacterMotionClip`, `validate_character_motion_clip`)
- Python Adapter: `unreal/Python/character_sdk/motion_schema.py`

Supported normalized fields:
- Coordinate & unit metadata (`UNREAL_Z_UP` / `BLENDER_Z_UP` / `GLTF_Y_UP`, `centimeters` / `meters`, `frame_rate_fps`).
- Explicit acyclic `bone_hierarchy`.
- Per-frame `joint_transforms`, optional `finger_transforms`, `facial_blendshapes` (clamped `[0.0, 1.0]`), `eye_gaze_yaw_pitch`, `foot_contacts`, and `root_delta`.
- Capture integrity enforcement: `synthesized_gap_fill: true` is rejected as an error; `occluded` flags and `missing_joints` arrays are preserved and counted honestly.

## Verified Export & Import Chain

1. **Blender 4.5.9 LTS (`unreal/Python/character_sdk/blender_character_rig.py`)**:
   - Constructed 18-bone UE5 Mannequin hierarchy (`root`..`foot_l/r`), 546-vertex skinned mesh with Smart UV project, and 6 ARKit shape keys + Basis.
   - Baked 60-frame walk cycle + 60fps OpenFaceFX speech curves -> exported:
     - Binary Kaydara FBX v`7400` (`199,516` bytes, SHA-256 `2290a64686d1a198c99161c94832b8caa7c2fc77a2ac8e6be12186b1b1e91bd5`)
     - glTF v`2` GLB (`258,648` bytes, SHA-256 `180a3d2514f19cd21cf65ef432640bf0328bf502a5cf7784fba1f60e668a5207`)
2. **Unreal Engine `5.8.4` (`CharacterRealismLab`)**:
   - Imported into `/Game/Characters/SDKCharacter/SKM_SDKCharacter_Motion`, `SKM_SDKCharacter_Motion_Anim` (`1.9667 s`), `SKM_SDKCharacter_Motion_Skeleton` (`19` skeleton nodes), and `M_Character_Suit`.
   - Verified intact after closing and reopening in an independent Unreal session.

## Video Tracking Status

`VideoIntoBlenderModel` (`CE-R02`, Apache-2.0) requires `opencv-python` (`cv2`) and `mediapipe`, which are currently absent from host Python 3.12 (`v2bm_video_ready: false`). Video-to-3D capture remains honestly marked `BLOCKED` on host until those packages are installed.
