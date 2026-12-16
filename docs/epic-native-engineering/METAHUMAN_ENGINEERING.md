# MetaHuman, OpenRigLogic & ML Deformer Integration

## Installed UE 5.8.4 Stack (`uesdk native metahuman-stack`)

Probed across 12 native Unreal plugins under `D:\UE_5.8`:
- **Available / Supported:** `MetaHumanCharacter`, `MetaHumanSDK`, `MetaHumanAnimator`, `RigLogic`, `HairStrands`, `ControlRig`, `IKRig`, `MLDeformerFramework`, `ChaosCloth`, `PoseSearch`.
- **Experimental in UE 5.8.4:** `Mutable`, `ChaosFlesh`.
- **Hardware Guard (`RTX 2050 4096 MB VRAM`):** Card-based hair grooms (`forced_min_lod >= 1`) recommended for real-time 1080p stability (`balanced` / `high` profiles); full strand grooms restricted to offline rendering (`cinematic`).

## Modern OpenRigLogic vs Legacy DNA & MLDeformer
- `R053` `OpenRigLogic` (`MIT`): Modern runtime/DNA compatibility baseline (`adapter_recommendation: openriglogic_mit`).
- `R054` `MetaHuman-DNA-Calibration` (`Proprietary`): Quarantined (`PROPRIETARY_LOCAL_ONLY`); never overwrites modern MetaHuman DNA files.
- `R043` `MayaMLDeformer` (`MIT`): Source targets Autodesk Maya (`application_version=5.5`); marked `CONDITIONAL_EXPERIMENTAL` on Blender Alembic caches without purchasing Maya.
- `R049` `MobuLiveLink` (`MIT`): MotionBuilder C++ plugin reference; OpenFaceFX MIT ARKit 61-column LiveLink CSV serves as the zero-cost facial alternative.
