---
name: ue-riglogic
description: "Configure and validate UE 5.8.4 RigLogic evaluation and MetaHuman joint/groom budgets on constrained VRAM GPUs."
---

# ue-riglogic

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `MIT`
- **Source Provenance:** CE-R01 OpenRigLogic & UE 5.8.4 RigLogic Plugin
- **Capability ID:** `character-riglogic-profiles`

## Purpose & Scope
Evaluate Unreal Engine 5.8.4 `RigLogic` (`Engine/Plugins/Animation/RigLogic/RigLogic.uplugin`) and select VRAM-safe character quality budgets.

## Profiles
- `eco`: `forced_min_lod=2`, max 120 joints, `cards_low`, cloth off (~450 MB).
- `balanced`: `forced_min_lod=1`, max 280 joints, `cards_medium`, cloth on (~950 MB).
- `high`: `forced_min_lod=0`, max 512 joints, `cards_high` on 4GB VRAM (~1550 MB).
- `cinematic`: `strands_full` (~3950 MB — triggers honest RTX 2050 4GB VRAM warning for real-time).
