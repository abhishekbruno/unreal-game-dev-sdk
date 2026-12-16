---
name: ue-lip-synchronization
description: "Generate coarticulated speech phoneme/viseme facial animation curves, Epic LiveLink CSVs, and Unreal motion clips via MIT OpenFaceFX."
---

# ue-lip-synchronization

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `MIT`
- **Source Provenance:** CE-R05 OpenFaceFX (MIT)
- **Capability ID:** `character-speech-lipsync`

## Purpose & Scope
Generate deterministic speech lip-sync curves using **OpenFaceFX** (`CE-R05`, MIT, pure `numpy`):
1. `unreal/Python/character_sdk/lipsync_openfacefx.py`: WAV + transcript -> Oculus visemes -> coarticulated ARKit curves (`lipsync_livelink.csv`, `lipsync_curves.json`, `speech_motion_clip.json`).
2. `uesdk character lipsync-audit --input <lipsync_curves.json>`: checks positive FPS, jaw peak articulation (`> 0.05`), and bilabial closure detection (`MouthClose`/`MouthPressLeft`).
