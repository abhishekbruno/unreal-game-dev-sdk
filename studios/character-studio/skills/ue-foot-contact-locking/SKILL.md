---
name: ue-foot-contact-locking
description: "Detect and audit stance-phase foot sliding across Z-up centimeters and M-to-cm converted motion clips."
---

# ue-foot-contact-locking

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `SDK-ORIGINAL`
- **Source Provenance:** original SDK + CE-R02 stance IK pattern
- **Capability ID:** `character-foot-contact-audit`

## Purpose & Scope
Prevent ice-skating artifacts by enforcing explicit `foot_contacts` states (`left_grounded`, `right_grounded`, world coordinates) and auditing horizontal drift during stance phases.

## Acceptance Criteria
- Stance horizontal displacement <= `2.5 cm/frame` in `uesdk character validate-motion`.
- Preserve Unreal `Z-up` centimeter coordinates during Blender/Unreal export.
