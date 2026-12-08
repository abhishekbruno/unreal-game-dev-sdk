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

## Authenticated organization enumeration

The authenticated GitHub REST request followed pagination to completion and returned 66 repository records: 60 public and 6 non-public. Targeted REST and Git checks confirmed authorized read access to UnrealEngine and ARTv2. No restricted source was downloaded. Non-public metadata remains local.

| Public repository | Default branch | Archived | License indicator |
| --- | --- | --- | --- |
| [EpicGames/.github](https://github.com/EpicGames/.github) | main | No | Unknown |
| [EpicGames/AjaMedia](https://github.com/EpicGames/AjaMedia) | master | Yes | MIT |
| [EpicGames/AndroidCamera](https://github.com/EpicGames/AndroidCamera) | master | Yes | MIT |
| [EpicGames/BlackmagicMedia](https://github.com/EpicGames/BlackmagicMedia) | master | Yes | MIT |
| [EpicGames/BlenderTools](https://github.com/EpicGames/BlenderTools) | main | No | MIT |
| [EpicGames/CommandletPlugin](https://github.com/EpicGames/CommandletPlugin) | master | Yes | BSD-3-Clause |
| [EpicGames/deadline](https://github.com/EpicGames/deadline) | main | No | MIT |
| [EpicGames/DirectXShaderCompiler](https://github.com/EpicGames/DirectXShaderCompiler) | main | No | NOASSERTION |
| [EpicGames/eac-ebpf](https://github.com/EpicGames/eac-ebpf) | main | No | GPL-2.0 |
| [EpicGames/EOS-Getting-Started](https://github.com/EpicGames/EOS-Getting-Started) | main | No | MIT |
| [EpicGames/Epic-Design-System](https://github.com/EpicGames/Epic-Design-System) | main | No | MIT |
| [EpicGames/ExrMedia](https://github.com/EpicGames/ExrMedia) | master | Yes | BSD-3-Clause |
| [EpicGames/GDC2016](https://github.com/EpicGames/GDC2016) | master | Yes | BSD-3-Clause |
| [EpicGames/GLTFWebViewer](https://github.com/EpicGames/GLTFWebViewer) | main | Yes | MIT |
| [EpicGames/HoverPlugin](https://github.com/EpicGames/HoverPlugin) | master | Yes | BSD-3-Clause |
| [EpicGames/include-what-you-use](https://github.com/EpicGames/include-what-you-use) | master | No | NOASSERTION |
| [EpicGames/JSONLiveLink](https://github.com/EpicGames/JSONLiveLink) | master | Yes | MIT |
| [EpicGames/Linter](https://github.com/EpicGames/Linter) | main | No | MIT |
| [EpicGames/LinuxUEKernelTools](https://github.com/EpicGames/LinuxUEKernelTools) | main | No | GPL-2.0 |
| [EpicGames/LoadingScreen](https://github.com/EpicGames/LoadingScreen) | master | Yes | MIT |
| [EpicGames/LogiLed](https://github.com/EpicGames/LogiLed) | master | Yes | BSD-3-Clause |
| [EpicGames/lore](https://github.com/EpicGames/lore) | main | No | MIT |
| [EpicGames/lore-desktop](https://github.com/EpicGames/lore-desktop) | main | No | MIT |
| [EpicGames/lore-dotnet](https://github.com/EpicGames/lore-dotnet) | main | No | MIT |
| [EpicGames/lore-go](https://github.com/EpicGames/lore-go) | main | No | MIT |
| [EpicGames/lore-js](https://github.com/EpicGames/lore-js) | main | No | MIT |
| [EpicGames/lore-python](https://github.com/EpicGames/lore-python) | main | No | MIT |
| [EpicGames/lore-vs-code-plugin](https://github.com/EpicGames/lore-vs-code-plugin) | main | No | MIT |
| [EpicGames/MayaLiveLink](https://github.com/EpicGames/MayaLiveLink) | master | Yes | Unknown |
| [EpicGames/MayaMLDeformer](https://github.com/EpicGames/MayaMLDeformer) | master | No | MIT |
| [EpicGames/MeMedia](https://github.com/EpicGames/MeMedia) | master | Yes | MIT |
| [EpicGames/MetaHuman-DNA-Calibration](https://github.com/EpicGames/MetaHuman-DNA-Calibration) | main | No | NOASSERTION |
| [EpicGames/MobuLiveLink](https://github.com/EpicGames/MobuLiveLink) | master | No | MIT |
| [EpicGames/MotionCueingInterface](https://github.com/EpicGames/MotionCueingInterface) | master | Yes | BSD-3-Clause |
| [EpicGames/NdiMedia](https://github.com/EpicGames/NdiMedia) | master | Yes | BSD-3-Clause |
| [EpicGames/ObjectBrowser](https://github.com/EpicGames/ObjectBrowser) | master | Yes | MIT |
| [EpicGames/OpenRigLogic](https://github.com/EpicGames/OpenRigLogic) | main | No | MIT |
| [EpicGames/PhilipsHue](https://github.com/EpicGames/PhilipsHue) | master | Yes | MIT |
| [EpicGames/PixelStreamingInfrastructure](https://github.com/EpicGames/PixelStreamingInfrastructure) | master | No | MIT |
| [EpicGames/PixelStreamingInfrastructure-archived-2024](https://github.com/EpicGames/PixelStreamingInfrastructure-archived-2024) | master | Yes | MIT |
| [EpicGames/PythonSamples](https://github.com/EpicGames/PythonSamples) | main | Yes | Unknown |
| [EpicGames/raddebugger](https://github.com/EpicGames/raddebugger) | master | No | MIT |
| [EpicGames/RealityScan](https://github.com/EpicGames/RealityScan) | main | No | NOASSERTION |
| [EpicGames/ShaderConductor](https://github.com/EpicGames/ShaderConductor) | master | No | MIT |
| [EpicGames/Signup](https://github.com/EpicGames/Signup) | master | No | Unknown |
| [EpicGames/SPIRV-Cross](https://github.com/EpicGames/SPIRV-Cross) | master | No | Apache-2.0 |
| [EpicGames/SPIRV-Reflect](https://github.com/EpicGames/SPIRV-Reflect) | master | No | Apache-2.0 |
| [EpicGames/SPIRV-Tools](https://github.com/EpicGames/SPIRV-Tools) | master | No | Apache-2.0 |
| [EpicGames/TextAsset](https://github.com/EpicGames/TextAsset) | master | Yes | BSD-3-Clause |
| [EpicGames/ThirdParty](https://github.com/EpicGames/ThirdParty) | master | No | Unknown |
| [EpicGames/tk-config-unreal](https://github.com/EpicGames/tk-config-unreal) | master | No | NOASSERTION |
| [EpicGames/tk-config-unrealbasic](https://github.com/EpicGames/tk-config-unrealbasic) | main | No | NOASSERTION |
| [EpicGames/tk-framework-unrealqt](https://github.com/EpicGames/tk-framework-unrealqt) | master | No | NOASSERTION |
| [EpicGames/tk-unreal](https://github.com/EpicGames/tk-unreal) | master | No | NOASSERTION |
| [EpicGames/UEGeoCoordinates](https://github.com/EpicGames/UEGeoCoordinates) | master | Yes | MIT |
| [EpicGames/unreal-engine-skills-for-claude-code-plugin](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin) | main | No | MIT |
| [EpicGames/UnrealPixelStreamingOnAzure](https://github.com/EpicGames/UnrealPixelStreamingOnAzure) | main | Yes | MIT |
| [EpicGames/VlcMedia](https://github.com/EpicGames/VlcMedia) | master | Yes | BSD-3-Clause |
| [EpicGames/WindowsMessageHandlerExample](https://github.com/EpicGames/WindowsMessageHandlerExample) | master | Yes | BSD-3-Clause |
| [EpicGames/WineResources](https://github.com/EpicGames/WineResources) | main | No | MIT |
