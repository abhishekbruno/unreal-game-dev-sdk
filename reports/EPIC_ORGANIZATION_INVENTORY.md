# Epic Games organization inventory

Initial connector inventory. GitHub repository search returned 60 EpicGames rows. This is connector-visible metadata. Local authenticated pagination and restricted repository access remain unverified.

## Priority repository metadata

| Repository | Visibility | Default branch | Archived | License metadata |
| --- | --- | --- | --- | --- |
| [unreal-engine-skills-for-claude-code-plugin](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin) | public | main | No | MIT |
| [BlenderTools](https://github.com/EpicGames/BlenderTools) | public | main | No | MIT |
| [OpenRigLogic](https://github.com/EpicGames/OpenRigLogic) | public | main | No | MIT |
| [PythonSamples](https://github.com/EpicGames/PythonSamples) | public | main | Yes | Unknown |
| [raddebugger](https://github.com/EpicGames/raddebugger) | public | master | No | MIT |
| [PixelStreamingInfrastructure](https://github.com/EpicGames/PixelStreamingInfrastructure) | public | master | No | MIT |
| [EOS-Getting-Started](https://github.com/EpicGames/EOS-Getting-Started) | public | main | No | MIT |
| [Linter](https://github.com/EpicGames/Linter) | public | main | No | MIT |
| [CommandletPlugin](https://github.com/EpicGames/CommandletPlugin) | public | master | Yes | BSD-3-Clause |
| [MetaHuman-DNA-Calibration](https://github.com/EpicGames/MetaHuman-DNA-Calibration) | public | main | No | NOASSERTION |
| [ARTv2](https://github.com/EpicGames/ARTv2) | Not visible (404) | — | — | — |
| [RealityScan](https://github.com/EpicGames/RealityScan) | public | main | No | NOASSERTION |
| [MayaMLDeformer](https://github.com/EpicGames/MayaMLDeformer) | public | master | No | MIT |
| [MobuLiveLink](https://github.com/EpicGames/MobuLiveLink) | public | master | No | MIT |
| [MayaLiveLink](https://github.com/EpicGames/MayaLiveLink) | public | master | Yes | Unknown |
| [JSONLiveLink](https://github.com/EpicGames/JSONLiveLink) | public | master | Yes | MIT |
| [LoadingScreen](https://github.com/EpicGames/LoadingScreen) | public | master | Yes | MIT |
| [TextAsset](https://github.com/EpicGames/TextAsset) | public | master | Yes | BSD-3-Clause |
| [ObjectBrowser](https://github.com/EpicGames/ObjectBrowser) | public | master | Yes | MIT |
| [UEGeoCoordinates](https://github.com/EpicGames/UEGeoCoordinates) | public | master | Yes | MIT |
| [GLTFWebViewer](https://github.com/EpicGames/GLTFWebViewer) | public | main | Yes | MIT |
| [MotionCueingInterface](https://github.com/EpicGames/MotionCueingInterface) | public | master | Yes | BSD-3-Clause |
| [UnrealEngine](https://github.com/EpicGames/UnrealEngine) | Not visible (404) | — | — | — |

License metadata requires component review before redistribution. Only the existing Epic skills snapshot has a selected commit in the recovered source manifest. No new repositories were downloaded.

## Selected references

| Repository | Selected commit | Recommendation |
| --- | --- | --- |
| Unreal Engine skills | [0e27bde](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin/tree/0e27bde2b55c5d3f6948532f4296aaa3654d8f4b) | Reuse the recovered snapshot. Map selected workflows to the installed bridge before adaptation. |
| BlenderTools | [04cae45](https://github.com/EpicGames/BlenderTools/tree/04cae45d71874a37d75522f4a694a5d4aae32147) | Reference Send to Unreal and UE to Rigify. Verify the local Blender version and export and import behavior before enabling. |
| OpenRigLogic | [d3d329b](https://github.com/EpicGames/OpenRigLogic/tree/d3d329bbd6992ac38adc1c1b24203ceb998f75c0) | Select the 5.8 release branch. Start with read-only DNA identification and rig evaluation against controlled fixtures. |
| PythonSamples | [5fe8388](https://github.com/EpicGames/PythonSamples/tree/5fe838861dca1a69b0884338f602e755249296f4) | Reference archived editor scripting patterns. Port only after confirming current Unreal APIs and an authorized bridge operation. |
| MetaHuman DNA Calibration | [8297ff1](https://github.com/EpicGames/MetaHuman-DNA-Calibration/tree/8297ff1bd6f1692a6e221aa8395a66486e5a53c9) | Retain as a legacy reference. Its README limits compatibility to characters created with UE 5.5 or earlier. |
