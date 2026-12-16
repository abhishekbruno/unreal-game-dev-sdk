# Character Engineering Resource Vault Audit (`CE-R01` – `CE-R11`)

All eleven authorized ZIP archives were located locally, hashed via SHA-256, checked for path traversal and symlinks during safe extraction into `D:\work\folder\unreal-game-dev-sdk\.local\resource-vault\`, and audited against their root `LICENSE` files and `Unreal Engine 5.8.4`.

| ID | Archive Filename | Bytes | SHA-256 | Detected/Audited License | Integration Status |
|---|---|---|---|---|---|
| `CE-R01` | `OpenRigLogic-main.zip` | 1,489,974 | `847994f46c52fefb28a8e532d8427b07249c59791bdcdd7265ef25e0231cad1c` | `MIT` (Epic Games, Inc.) | `APPROVED_ADAPT_MIT` |
| `CE-R02` | `VideoIntoBlenderModel-main.zip` | 85,782,706 | `08ef2f35f1fd6785efa8e5e922bcde3a14ba4df4489113b41b55ab05a785b035` | `Apache-2.0` | `APPROVED_ADAPT_APACHE2` (blocked on host missing `cv2`/`mediapipe`) |
| `CE-R03` | `project-jatra-main.zip` | 396,799 | `cde3fd4b7a235dfc5208679918ac8cc130300cbf494a77e1825449a6fb8b101f` | `MIT` | `PRIMARY_LOCOMOTION_MIT` (`UE 5.8` native) |
| `CE-R04` | `GASP-Refactored-main.zip` | 720,532,691 | `eb89dc706d86573a6d79cec0e7652e679b47ef64e19dc0e3283adf4188bcfc41` | `MIT` (C++) / Epic Fab Standard License (`Content/GASP`) | `OPTIONAL_LOCOMOTION_MIXED_CONTENT` |
| `CE-R05` | `OpenFaceFX-main.zip` | 2,378,924 | `fe00abd168f39395711c03771134c1bb20f18074d71e84df572bd6b41673c2ca` | `MIT` | `APPROVED_ADAPT_MIT` (`1,232` unit tests passed) |
| `CE-R06` | `freemocap-main.zip` | 2,597,877 | `0c40177cf27bef3d1feb12f299a14f222f9783164b521a97d2db196f490d905a` | `AGPL-3.0` | `EXTERNAL_TOOL_ONLY_AGPL` (strict isolation) |
| `CE-R07` | `face-to-blendshape-3d-main.zip` | 580,343 | `f0d03448934e39bbac4585606b7f432b3d3b91e87290006c7f4adee14bb4aa5` | `MIT` | `APPROVED_ADAPT_MIT` |
| `CE-R08` | `Learned_Motion_Matching_UE5-main.zip` | 631,222,802 | `e845317ba544673c23519ff8503ba205c2dfc7a5639075c0fc7e75419c7e0a7e` | `UNKNOWN` (`EngineAssociation: 5.3`) | `QUARANTINED` (experimental disabled) |
| `CE-R09` | `MetaHuman-DNA-Calibration-main.zip` | 319,025,543 | `25d5dbe9c13122070e1f0b21c6bc425cfc9d8d6fd011ba5fadd8657f9d033045` | Proprietary (MetaHuman DNA Calibration License) | `QUARANTINED_LEGACY_PROPRIETARY` |
| `CE-R10` | `unreal-motion-master.zip` | 23,107 | `f76d158770e64c89d952552a7f23de2990c75ef8fcc35a0310f73cb28808bb29` | `UNKNOWN` (+ MediaPipe4U dependency) | `QUARANTINED` |
| `CE-R11` | `awesome-unreal-templates-blueprints-main.zip` | 247,843 | `29e68055fa2965bea7a80268d622de5d07ee8ea0fc12e732312ffffe703ac6a1` | `CC0-1.0` (Catalog only) | `CATALOG_REFERENCE_ONLY` |

Note: Extraction rejected zero path-traversal entries and zero unsafe symlinks across all eleven archives. `GASP-Refactored` required Windows `\\?\` extended-length path handling due to UAsset paths exceeding 260 characters.
