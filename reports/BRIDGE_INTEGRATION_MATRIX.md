# Bridge integration matrix

| Operation | Evidence | Current status |
| --- | --- | --- |
| Installed registration | Antigravity listed one enabled unreal-mcp registration | Available |
| Disposable project initialization | Installed read-only gateway accepted the exact SDK-owned project and UE 5.8.4 editor on a loopback listener | Verified |
| Gateway tool discovery | Exposed three tools: list_toolsets, describe_toolset and call_tool | Verified |
| Native toolset discovery | list_toolsets returned 67 catalog entries | Verified catalog |
| Active level inspection | SceneTools.get_current_level returned /Temp/Untitled_1 | Verified read |
| Scene mutation, assets, persistence and Play In Editor | Read-only probe did not exercise mutation or PIE | Unverified |

The original Cube endpoint had no listener at recovery time. This evidence comes from the separate disposable SDK certification project.

The native world-state extension was loaded only in the SDK disposable project. It reported an untitled map with no dirty packages. After human approval, the bridge created and opened `/Game/SDKCertification/L_SDKCertification`. The gateway reported a clean single-package level. A separate filesystem check matched the reported 49,169-byte map. The startup map was left as configured.
The human-approved material instance plan completed 3 of 3 operations. The bridge created the instance, verified the Color vector (0.125, 0.5, 1.0, 1.0), saved the asset, and verified it was clean. A separate filesystem check found the 7095-byte material instance package. It was not reopened during this check.
The actor plan reconciled all three approved steps. It placed the engine cube as SDK_Certification_Cube, verified the actor label and the new transform at (300, 100, 200) with scale (2, 1, 1), and verified map persistence after reopening.

A startup-map request through the installed gateway failed with Unreal's "not a valid object path for property EditorStartupMap" diagnostic. The gateway passed a package path where that property requires an object path. A session-only editor launch override with the full object path opened the saved certification map. The guarded gateway independently confirmed that map was active, clean and ready for mutation. No persistent startup configuration was needed for this test.
