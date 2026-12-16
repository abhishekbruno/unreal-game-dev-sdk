---
name: ue-metahuman-dna
description: "Inspect and validate MetaHuman .dna files via MIT OpenRigLogic while blocking uncertified legacy DNA Calibration writes."
---

# ue-metahuman-dna

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `MIT`
- **Source Provenance:** CE-R01 OpenRigLogic (Copyright (c) 2026 Epic Games, Inc.)
- **Capability ID:** `character-dna-inspect`

## Purpose & Scope
Inspect and validate MetaHuman `.dna` facial/body calibration packages using **OpenRigLogic** (`CE-R01`, MIT, Copyright (c) 2026 Epic Games, Inc.).

## Activation Triggers
- Inspecting `.dna` file validity, SHA-256 integrity, or MetaHuman skeleton/rig version compatibility in UE 5.8.4.
- Checking whether legacy MetaHuman DNA Calibration is permitted (blocked unless isolated/certified).

## Execution & Verification
- Rust CLI: `uesdk character inspect-dna --path <file.dna>`
- Rust MCP: `character_inspect_dna`
- Python Adapter: `unreal/Python/character_sdk/dna_riglogic_adapter.py` (`inspect_dna_binary`, `audit_ue_metahuman_plugins`)
- Failure Policy: Never mutate or overwrite an unrecognized or invalid `.dna` container.
