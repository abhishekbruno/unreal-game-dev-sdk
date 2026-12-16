# Character Engineering License & Provenance Policy

## Redistribution & Source Boundaries

1. **Permissive Approved Repositories (`MIT` / `Apache-2.0` / `CC0-1.0`)**:
   - `CE-R01` (`OpenRigLogic`, MIT, Copyright (c) 2026 Epic Games, Inc.)
   - `CE-R02` (`VideoIntoBlenderModel`, Apache-2.0; note automated text scans must read root `LICENSE` rather than comparison tables in `README.md` that reference `YOLOv8` AGPL alternatives)
   - `CE-R03` (`Project Jatra`, MIT)
   - `CE-R05` (`OpenFaceFX`, MIT)
   - `CE-R07` (`face-to-blendshape-3d`, MIT)
   - `CE-R11` (`awesome-unreal-templates-blueprints`, CC0-1.0 catalog; each linked upstream repository retains its own license and must be checked individually prior to use)

2. **Mixed-License Asset Boundary (`CE-R04 GASP-Refactored`)**:
   - C++ plugin source (`GASP`, `GASPCamera`, `GASPExtras`, `GASPEditor`) carries an MIT `LICENSE.md`.
   - Bundled `Content/GASP/` binary `.uasset` and `.umap` files are derived from Epic's Game Animation Sample Project (Fab Standard License) and MUST NOT be redistributed as permissive SDK source assets.

3. **AGPL-3.0 Isolation (`CE-R06 FreeMoCap`)**:
   - `FreeMoCap` is licensed under GNU `AGPL-3.0`.
   - **Rule:** Never copy `freemocap` source code into MIT/Apache SDK crates or plugins. Treat `FreeMoCap` strictly as an optional external application interfacing exclusively via normalized motion interchange files (`CharacterMotionClip v1.0.0`, BVH, or FBX).

4. **Quarantined Sources (`CE-R08`, `CE-R09`, `CE-R10`)**:
   - `CE-R08` (`Learned_Motion_Matching_UE5-main.zip`): Lacks a `LICENSE` file and targets UE `5.3`; quarantined and disabled by default.
   - `CE-R09` (`MetaHuman-DNA-Calibration-main.zip`): Epic proprietary `MetaHuman DNA Calibration License Agreement` (`Internal Production License`); excluded from SDK redistribution; superseded by `CE-R01` (`OpenRigLogic`, MIT).
   - `CE-R10` (`unreal-motion-master.zip`): Unlicensed repository depending on third-party `MediaPipe4U`; fully quarantined.

Machine-readable manifests live under `.local/resource-vault/` outside Git-tracked directories.
