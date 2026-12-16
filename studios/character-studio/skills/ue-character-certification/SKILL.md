---
name: ue-character-certification
description: "Certify character assets, skeletal persistence, lip-sync timing, stair/slope physics contracts, and 1080p performance cleanly without fabricated evidence."
---

# ue-character-certification

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `SDK-ORIGINAL`
- **Source Provenance:** original SDK + CharacterRealismLab protocol
- **Capability ID:** `character-realism-certification`

## Purpose & Scope
Final quality gate for Character Studio deliverables:
1. Verify provenance & license clearance (confirm no quarantined CE-R08/CE-R09/CE-R10 or unisolated CE-R06 AGPL code).
2. Validate `CharacterMotionClip v1.0.0`, capsule/step/slope physics (`uesdk character physics-check`), and lip-sync curves (`uesdk character lipsync-audit`).
3. Verify Kaydara FBX 7400 / GLB exports and live UE 5.8.4 `.uasset` import + reopen persistence.
