# Facial Animation & Speech Lip-Sync Pipeline

## Architecture & Scope Boundary

Facial motion and audio-driven lip synchronization are implemented with strict scope honesty:
- **Speech Lip-Sync (`CE-R05` `OpenFaceFX`, MIT)**: Audio WAV + transcript -> Oculus 15 visemes + coarticulation -> ARKit 52 blendshape preset -> Epic LiveLink 61-column CSV + Unreal curve JSON + `CharacterMotionClip v1.0.0`.
- **Blendshape Reference (`CE-R07` `face-to-blendshape-3d`, MIT)**: Coarse ARKit 52 expression proxy normalization (`[0.0, 1.0]`).
- **Explicit Disclaimer**: Audio lip-sync (`ue-lip-synchronization`) does **not** claim full emotional facial acting or anatomical FACS muscle simulation.

## Verified Execution Results

1. **Upstream `OpenFaceFX` Suite**: Executed `pytest` in `.local/resource-vault/extracted/character-engineering/OpenFaceFX/OpenFaceFX-main/tests` (excluding `e2e`) -> **1,232 passed in 27.01s**.
2. **SDK Adapter (`unreal/Python/character_sdk/lipsync_openfacefx.py`)**:
   - Synthesized deterministic `2.4 s` speech-cadence WAV at `16 kHz`.
   - Generated `144` frames at `60 fps` (`19` active ARKit LiveLink columns, `22` curve channels).
3. **Rust Validation & Audit**:
   - `uesdk character validate-motion` -> `valid: true`, `duration_sec: 2.383333`.
   - `uesdk character lipsync-audit` -> `valid: true`, `jaw_open_peak: 0.4949`, `bilabial_closure_detected: true`.
4. **Blender -> UE 5.8.4 Morph Target Readback**:
   - All 6 ARKit morph targets (`JawOpen`, `MouthClose`, `MouthFunnel`, `EyeBlinkLeft`, `EyeBlinkRight`, `BrowInnerUp`) persisted on `/Game/Characters/SDKCharacter/SKM_SDKCharacter_Motion` across Unreal session restart.
