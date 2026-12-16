# Locomotion Architecture Comparison: Project Jatra vs GASP-Refactored vs LMM

## Evaluated Candidates

| Dimension | `CE-R03` Project Jatra | `CE-R04` GASP-Refactored | `CE-R08` Learned Motion Matching UE5 |
|---|---|---|---|
| **License** | `MIT` (clean repository) | `MIT` (C++ modules) + Epic Fab Content License (`Content/GASP/.uasset`) | `UNKNOWN` (no LICENSE file) |
| **Target UE Version** | Native `5.8` (`ProjectJatra.uproject`) | UE5 modular plugin (`GASP`, `GASPCamera`, `GASPExtras`, `GASPEditor`) | UE `5.3` (`Testing.uproject`) |
| **Movement Base** | CharacterMovementComponent + Data Assets + Gameplay Tags | `Mover 2.0` + `NetworkPrediction` (`UGASPMoverComponent`) | Experimental Neural Controller |
| **Motion Stack** | `PoseSearch`, `MotionTrajectory`, `MotionWarping`, `AnimationWarping` | `PoseSearch`, `MotionWarping`, `AnimationWarping`, `Chooser`, `BlendStack`, `RigLogic` | Custom thesis inference model |
| **Bundled Binary Bloat** | Minimal (`0` copied sample uassets at repo root) | `3,000+` `.uasset`/`.umap` files (`~720 MB` ZIP) | Sample project assets & weights |
| **SDK Decision** | **SELECTED PRIMARY ARCHITECTURE** | **OPTIONAL MODULAR ALTERNATIVE** | **QUARANTINED / DISABLED BY DEFAULT** |

## Enforced Non-Conflict Policy

The Rust validator `validate_locomotion_selection` in `crates/sdk-assets/src/character.rs` (`uesdk character locomotion-select`) enforces:
1. Only one active primary locomotion stack may be configured per project (`dual_mandatory_requested = true` is rejected).
2. `Learned Motion Matching UE5` (`CE-R08`) cannot be activated by default (`experimental_lmm_opt_in = false` returns a hard blocker).
3. `GASP-Refactored` remains an explicit opt-in architecture when networked `Mover 2.0` prediction is specifically requested, with its Content EULA boundary preserved.
