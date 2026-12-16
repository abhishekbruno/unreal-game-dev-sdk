# Quarantined & Restricted Character Engineering Sources Report

## Summary

Per security, licensing, and Unreal Engine compatibility requirements, unlicensed or proprietary upstream repositories are strictly isolated inside `.local/resource-vault/` (ignored by `.gitignore`) and blocked from automatic installation or code redistribution.

| ID | Archive | SHA-256 | Reason | Policy Enforced |
|---|---|---|---|---|
| `CE-R08` | `Learned_Motion_Matching_UE5-main.zip` | `e845317ba544673c23519ff8503ba205c2dfc7a5639075c0fc7e75419c7e0a7e` | No `LICENSE` file in repository; targets `EngineAssociation: 5.3`; thesis model weights lack commercial clearance. | `QUARANTINED`; `uesdk character locomotion-select --arch lmm` disabled by default. |
| `CE-R09` | `MetaHuman-DNA-Calibration-main.zip` | `25d5dbe9c13122070e1f0b21c6bc425cfc9d8d6fd011ba5fadd8657f9d033045` | Epic proprietary `MetaHuman DNA Calibration License Agreement` (`Internal Production License`); legacy DNA format workflow. | `QUARANTINED_LEGACY_PROPRIETARY`; `legacy_calibration_allowed=false` in `inspect_dna_file`; use `CE-R01` `OpenRigLogic` (`MIT`) instead. |
| `CE-R10` | `unreal-motion-master.zip` | `f76d158770e64c89d952552a7f23de2990c75ef8fcc35a0310f73cb28808bb29` | No identifiable redistribution license; depends on licensed third-party `MediaPipe4U`; targets UE 5.5 paths. | `QUARANTINED`; zero code copied or exposed in SDK crates/skills. |
| `CE-R06` *(Boundary)* | `freemocap-main.zip` | `0c40177cf27bef3d1feb12f299a14f222f9783164b521a97d2db196f490d905a` | Licensed under `AGPL-3.0` copyleft. | Kept strictly isolated as an optional external application (`ue-markerless-mocap`) exporting normalized interchange files only. |
