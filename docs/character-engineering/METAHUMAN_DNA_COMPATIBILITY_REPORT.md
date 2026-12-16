# MetaHuman DNA & RigLogic Compatibility Report

## Engine & Plugin Verification (`D:\UE_5.8`)

Probed `UE 5.8.4` (`Changelist 58902052`) plugins on disk:
- `RigLogic`: Present (`Engine/Plugins/Animation/RigLogic/RigLogic.uplugin`)
- `MetaHumanSDK`: Present (`Engine/Plugins/MetaHuman/MetaHumanSDK/MetaHumanSDK.uplugin`)
- `MetaHumanCharacter`: Present (`Engine/Plugins/MetaHuman/MetaHumanCharacter/MetaHumanCharacter.uplugin`)
- `MetaHumanLiveLink`: Present (`Engine/Plugins/MetaHuman/MetaHumanLiveLink/MetaHumanLiveLink.uplugin`)
- `ControlRig`: Present (`Engine/Plugins/Animation/ControlRig/ControlRig.uplugin`)

## Modern OpenRigLogic vs Legacy DNA Calibration

- **Modern Workflow (`CE-R01` `OpenRigLogic`, MIT)**: Provides native C++ + Python DNA read/write and Unreal-matching runtime RigLogic evaluation (`dna`, `riglogic`, `spyus` CMake targets audited). Selected as the recommended adapter (`adapter_recommendation: "openriglogic_mit"`).
- **Legacy Workflow (`CE-R09` `MetaHuman-DNA-Calibration`, Proprietary)**: Quarantined outside SDK redistribution. `uesdk character inspect-dna` and `dna_riglogic_adapter.py` keep `legacy_calibration_allowed = false`.

## Guarded Read-Only Signature Inspection

`inspect_dna_file` in `crates/sdk-assets/src/character.rs` computes SHA-256 and verifies standard binary `DNA` header signatures without modifying source `.dna` bytes. Invalid or unrecognized DNA headers trigger a refusal warning before any Unreal mutation is attempted.
