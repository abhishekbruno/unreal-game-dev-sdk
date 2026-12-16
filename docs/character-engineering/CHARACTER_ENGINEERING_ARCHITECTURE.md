# Character Engineering Architecture

## Overview

The Character Engineering, MetaHuman Integration, and Human Motion Intelligence expansion extends `character-studio` and the existing Rust workspace (`crates/sdk-core`, `crates/sdk-assets`, `crates/sdk-mcp`, `crates/sdk-cli`) without introducing unnecessary crates or breaking SDK V1/V2 compatibility.

## System Topology

```text
Google Antigravity
  └── unreal-game-development-sdk (antigravity/skills/unreal-game-development-sdk/SKILL.md)
        └── sdk-character-workflow (Dynamic Character Director: skills/sdk-character-workflow/SKILL.md)
              ├── 13 Specialist Character Skills (studios/character-studio/skills/)
              ├── Existing 7 Character Studio Skills (ue-metahuman-pipeline, ue-character-movement, etc.)
              ├── Rust Control Plane
              │     ├── crates/sdk-core: VerificationLevel (13 tiers)
              │     ├── crates/sdk-assets/src/character.rs: CharacterMotionClip v1.0.0 validator,
              │     │     MetaHuman DNA inspector, Locomotion selector, Physics validator,
              │     │     Hardware-aware Profiles, Lip-Sync audit, Dependency prober, Skill Router
              │     ├── crates/sdk-mcp: character_validate_motion, character_inspect_dna,
              │     │     character_profiles, character_route_skills, character_check_dependencies
              │     └── crates/sdk-cli: `uesdk character <subcommand>`
              ├── Python & Blender Adapters (unreal/Python/character_sdk/)
              │     ├── motion_schema.py (Z-up cm normalization + JSON validator)
              │     ├── lipsync_openfacefx.py (MIT OpenFaceFX CE-R05 -> LiveLink CSV & curves)
              │     ├── dna_riglogic_adapter.py (MIT OpenRigLogic CE-R01 + UE 5.8 plugin checks)
              │     └── blender_character_rig.py (Blender 4.5.9 LTS articulated FBX 7400 + GLB export)
              └── Unreal Engine 5.8.4 Native Runtime (D:\UE_5.8)
                    └── RigLogic, MetaHumanSDK, PoseSearch, MotionTrajectory, MotionWarping, IKRig, ControlRig
```

## Preservation Guarantees

- All 7 V1 `plugins/` bundles remain intact (`tests/test_sdk_packages.py`).
- All 12 workspace crates compile cleanly under `cargo clippy --workspace --all-targets -- -D warnings`.
- Loopback-only MCP (`127.0.0.1`), operator approval gates, and dirty-world protections remain enforced.
- Zero external paid APIs or cloud compute (`₹0` budget).
