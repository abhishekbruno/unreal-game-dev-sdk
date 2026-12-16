# Character Engineering Dependency Matrix

Probed via `uesdk.exe character check-deps --engine D:\UE_5.8` on Windows 11 (`NVIDIA GeForce RTX 2050 4096 MB VRAM`, `16,105 MB RAM`).

## Host Application & Python Environment

| Dependency | Detected Version / Status | Used By | Availability |
|---|---|---|---|
| Unreal Engine | `5.8.4` (`D:\UE_5.8`) | Live character import, animation, lighting, PIE | `INSTALLED` |
| Blender | `4.5.9 LTS` (`D:\work\living-throne\tools\blender-4.5.9-windows-x64\blender.exe`) | Articulated armature, morph keys, FBX 7400/GLB export | `INSTALLED` |
| Python Host | `Python 3.12.10` | `unreal/Python/character_sdk/` adapters | `INSTALLED` |
| `numpy` | `2.5.4` | `OpenFaceFX` (`CE-R05`), motion math | `INSTALLED` |
| `scipy` | `1.18.1` | Signal smoothing / scientific utilities | `INSTALLED` |
| `onnxruntime` | `1.31.1` | Optional inference runtime | `INSTALLED` |
| `torch` | `2.15.0+cpu` | Optional CPU ML tooling | `INSTALLED` |
| `pytest` | `8.4.2` | `OpenFaceFX` verification (`1,232` passed) | `INSTALLED` |
| `opencv-python` (`cv2`) | Missing (`ModuleNotFoundError`) | `VideoIntoBlenderModel` (`CE-R02`) video decoding | `MISSING (BLOCKED)` |
| `mediapipe` | Missing (`ModuleNotFoundError`) | `VideoIntoBlenderModel` (`CE-R02`) Pose/Hand/Face | `MISSING (BLOCKED)` |

## Unreal Engine 5.8.4 Built-In Plugins (`D:\UE_5.8\Engine\Plugins`)

- `RigLogic`: Present (`Engine/Plugins/Animation/RigLogic/RigLogic.uplugin`)
- `PoseSearch`: Present (`Engine/Plugins/Animation/PoseSearch/PoseSearch.uplugin`)
- `MotionWarping`: Present (`Engine/Plugins/Animation/MotionWarping/MotionWarping.uplugin`)
- `IKRig`: Present (`Engine/Plugins/Animation/IKRig/IKRig.uplugin`)
- `ControlRig`: Present (`Engine/Plugins/Animation/ControlRig/ControlRig.uplugin`)
- `MetaHumanSDK`: Present (`Engine/Plugins/MetaHuman/MetaHumanSDK/MetaHumanSDK.uplugin`)
- `MotionTrajectory`: Present (`Engine/Plugins/Experimental/Animation/MotionTrajectory/MotionTrajectory.uplugin`)
- `Mover`: Present (`Engine/Plugins/Experimental/Mover/Mover.uplugin`)

## Honest Capability Status Consequence

Because `cv2` and `mediapipe` are absent from the host Python 3.12 environment, `character-video-mocap-preflight` (`ue-video-motion-reconstruction`) is registered with status `BLOCKED` and `verification_level: DEPENDENCY_AUDITED` until installed in a compliant virtualenv. `OpenFaceFX` (`numpy` only) is `openfacefx_ready: true` and offline-verified.
