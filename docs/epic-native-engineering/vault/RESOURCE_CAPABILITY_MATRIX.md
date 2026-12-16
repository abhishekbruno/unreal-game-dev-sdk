# Resource-to-Capability Intelligence Matrix

| Department | Reference Archives | Native Unreal Fallback | SDK Executable Integration | Status |
|---|---|---|---|---|
| Native Engine & API | `R001`, `R002`, `R003` | Installed `D:\UE_5.8` headers/Build.cs/uplugin | `uesdk native discover-engine`, `native_source_index.py` | `OFFLINE_VERIFIED` |
| Shader & Compute | `R018` (`DXC`), `R003` | Windows SDK `dxc.exe` SM6 | `uesdk native shader-validate` (7 cases) | `OFFLINE_VERIFIED` |
| Blender & Asset Pipeline | `R014`, `R015`, `R017` | UE 5.8 FBX/GLB Import | `blender_tools_adapter.py`, `blender_character_rig.py`, `uesdk assets` | `BLENDER_VERIFIED` / `UNREAL_HEADLESS_VERIFIED` |
| MetaHuman & Facial | `R053`, `R050`, `R051`, `R054` *(quarantined)* | UE 5.8 `RigLogic`, `MetaHumanSDK`, ARKit LiveLink | `uesdk character inspect-dna`, `lipsync_openfacefx.py`, `lipsync-audit` | `OFFLINE_VERIFIED` |
| Human Motion & Locomotion | `R044`, `R045`, `R046`, `R048`, `R049` | UE 5.8 `PoseSearch`, `MotionWarping`, `IKRig` | `CharacterMotionClip v1.0.0`, `locomotion-select`, `physics-check` | `OFFLINE_VERIFIED` (`R044` `BLOCKED` on missing `cv2`/`mediapipe`) |
| Debugging & VCS | `R055`, `R056` | Windows logs, Git | `uesdk native diagnose-log`, `toolchain-status` | `OFFLINE_VERIFIED` |
| Physics & Environment | `R019`–`R042` | UE 5.8 `Chaos`, `ChaosCloth`, `Water`, `Landscape`, `PCG` | Knowledge/reference architecture (`ue-chaos-engineering`, `ue-structural-engineering`) | `SOURCE_INSPECTED` / `REFERENCE_ASSISTED` |
