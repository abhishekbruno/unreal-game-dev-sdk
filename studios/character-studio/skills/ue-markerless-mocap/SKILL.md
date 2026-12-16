---
name: ue-markerless-mocap
description: "Exchange normalized motion files with optional external AGPL-3.0 FreeMoCap without copying AGPL code into SDK crates."
---

# ue-markerless-mocap

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `SDK-ORIGINAL (AGPL-3.0 Isolation Contract)`
- **Source Provenance:** CE-R06 FreeMoCap External Interface Contract
- **Capability ID:** `character-external-mocap-bridge`

## Purpose & Scope
Allow optional multi-camera markerless captures from an external user installation of **FreeMoCap** (`CE-R06`, AGPL-3.0) to feed our MIT/Apache pipeline strictly through normalized interchange files (`CharacterMotionClip` v1.0.0, BVH, or FBX).

## License Boundary
- NEVER copy AGPL-3.0 FreeMoCap Python modules into `crates/` or `unreal/Python/`.
- Validate every imported clip with `uesdk character validate-motion`.
