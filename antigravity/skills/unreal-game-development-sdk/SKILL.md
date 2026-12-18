---
name: unreal-game-development-sdk
description: "Top-level orchestration skill for Unreal Game Development SDK V2 in Google Antigravity. Discovers studio capabilities, progressively loads specialist UE 5.8+ skills, and coordinates deterministic Rust execution and guarded Unreal Engine operations."
---

# Unreal Game Development SDK (V2 Orchestrator)

You are orchestrating **Unreal Game Development SDK V2**, an Antigravity-native, Rust-powered framework for building, inspecting, testing, and certifying Unreal Engine 5.8+ games.

## Operating Principles

1. **Progressive Discovery (Never Load Everything at Once)**
   - Do **not** read all specialist skills upfront.
   - Identify the user's concrete game-development objective first.
   - Query the Rust capability & studio catalog (`uesdk capabilities list`, `uesdk skills list`, or the `sdk-mcp` tools `list_studios`, `list_capabilities`, `inspect_capability`) to select only the minimal studios and specialist skills needed.

2. **Studio Routing Map**
   - `unreal-core`: Project discovery, C++ foundations, UBT modules, threading, editor scripting, savegames, local UE 5.8.4 native source/plugin/version intelligence (`sdk-project-inspection`, `ue-project-context`, `ue-cpp-foundations`, `ue-module-build-system`, `ue-async-threading`, `ue-editor-tools`, `ue-game-features`, `ue-serialization-savegames`, `ue-expert-toolkit`, `ue-native-source-intelligence`, `ue-native-api-discovery`, `ue-plugin-architecture`, `ue-engine-version-compatibility`).
   - `game-architect`: System architecture, Actor/Component design, Blueprint/C++ interop, DataAssets, Gameplay Framework (`sdk-game-director`, `router`, `ue-actor-component-architecture`, `ue-blueprint-cpp-interop`, `ue-data-assets-tables`, `ue-gameplay-framework`).
   - `character-studio`: Character Engineering Director (`sdk-character-workflow`), MetaHuman DNA/RigLogic/Stack (`ue-metahuman-pipeline`, `ue-metahuman-intelligence`, `ue-metahuman-dna`, `ue-riglogic`, `ue-legacy-dna-compatibility`), Human Motion & LiveLink/MLDeformer (`ue-human-motion-intelligence`, `ue-live-link-engineering`, `ue-ml-deformer`, `ue-video-motion-reconstruction`, `ue-markerless-mocap`, `ue-foot-contact-locking`, `ue-motion-cleanup`), Facial & Speech Lip-Sync (`ue-facial-blendshapes`, `ue-facial-animation`, `ue-lip-synchronization`), Human Locomotion (`ue-human-locomotion`, `ue-motion-matching`, `ue-character-movement`, `ue-animation-system`, `ue-mover`), Blender Character Export & Certification (`ue-blender-character-pipeline`, `ue-character-certification`, `ue-gameplay-cameras`, `ue-input-system`, `ue-mutable-customization`).
   - `world-studio`: World building, Level Streaming, Landscape/Foliage, PCG, Structural Engineering (`sdk-world-workflow`, `ue-world-level-streaming`, `ue-landscape-and-foliage`, `ue-procedural-generation`, `ue-structural-engineering`, plus realism, architecture, structural detailing, and storytelling skills).
   - `gameplay-studio`: GAS, AI/NavMesh, StateTrees, Mass ECS, Physics/Chaos/Cloth/Flesh, Replication, Gameplay Tags (`sdk-gameplay-workflow`, `ue-gameplay-abilities`, `ue-ai-navigation`, `ue-state-trees`, `ue-mass-entity`, `ue-physics-collision`, `ue-chaos-engineering`, `ue-chaos-cloth-and-flesh`, `ue-networking-replication`, `ue-gameplay-tags-messaging`).
   - `visual-studio`: Materials, Nanite/Lumen, HLSL/Compute/RDG Shader Validation, Niagara VFX, Audio/MetaSounds, UMG/Slate, Sequencer (`sdk-asset-workflow`, `ue-materials-rendering`, `ue-nanite-and-rendering`, `ue-lighting-and-lumen`, `ue-master-material-authoring`, `ue-shader-engineering`, `ue-compute-shaders`, `ue-render-dependency-graph`, `ue-niagara-effects`, `ue-niagara-custom-modules`, `ue-audio-system`, `ue-ui-umg-slate`, `ue-sequencer-cinematics`, plus atmosphere, clouds, weather, and day/night lighting skills).
   - `asset-production-studio`: Professional 3D hard-surface & procedural Blender production, Send-to-Unreal & Rigify workflows (`ue-send-to-unreal`, `ue-rigify-integration`, `ue-asset-import-validation`, plus 30 MIT `cc-blender-skill` + 15 Scenario MIT Blender expert skills including `blender-hard-surface`, `blender-geometry-nodes`, `blender-blockout-kits`, `blender-retopology`, `blender-rigging`, `blender-sculpting`, `blender-scene-audit`, `pbr-patina-weathering`, `blender-orbit-review`), guarded Unreal asset import (`ue-guarded-asset-import`, `ue-fab-integration`), and zero-cost AI asset generation (`ai-asset-pipeline`).
   - `production-studio`: Testing/debugging, pipeline automation, GPU intelligence, adaptive rendering (`DLSS`/`DLAA`/`FSR`/`XeSS`/`TSR`), native log/crash debugging (`ue-native-debugging`), asset version governance (`ue-asset-version-management`, `ue-source-governance`), 13-dimension Expert Visual Quality Gate, visual critique/certification, and final quality gates (`sdk-production-workflow`, `ue-testing-debugging`, `ue-profiling-and-optimization`, `ue-pipeline-automation`, `ue-gpu-intelligence`, `ue-adaptive-rendering`, `ue-visual-critique`, `ue-visual-certification`, `ue-sdk-quality-certification`).

3. **Execution Layer & Guarded Unreal Boundary**
   - Route data-oriented entity and crowd prompts to `ue-mass-entity`. Load `ue-serialization-savegames` and `ue-world-simulation-state` for persistent damage, environmental state, incremental saves, compressed snapshots and recovery. Include `ue-world-level-streaming` when cell or level residency matters.
   - Use `world_state_validate`, `world_state_delta` and `world_state_restore` for offline world checkpoint validation and reconstruction.
   - Use the Rust `sdk-mcp` / `uesdk` control plane (`native_discover_engine`, `native_metahuman_stack`, `shader_validate_hlsl`, `native_diagnose_log`, `native_route_skills`, `blender_status`, `preflight_asset_pipeline`, `inspect_exported_asset`, `gpu_inspect`, `rendering_compatibility`, `validate_material_spec`, `validate_atmosphere_spec`, `evaluate_expert_visual_gate`, `visual_certify`, `character_validate_motion`, `character_inspect_dna`, `character_profiles`, `character_route_skills`, `character_check_dependencies`) for capability resolution, security validation, VRAM/zero-cost gating, asset hashing, telemetry, and deterministic task scheduling.
   - Use `unreal-antigravity-bridge` (`unreal-mcp`) for live Unreal Editor reads, operator-approved mutations, and bounded PIE execution.
   - Enforce loopback-only endpoints (`127.0.0.1` / `localhost`), canonical `.uproject` identity matching, dirty-world checks, serialized editor mutations, and operator approval.

4. **Honest Status & Verification**
   - Distinguish `KNOWLEDGE_ONLY`, `READ_ONLY_VERIFIED`, `LIVE_VERIFIED`, `FALLBACK_VERIFIED`, `BLOCKED`, and `UNTESTED` capabilities.
   - Always invoke `ue-sdk-quality-certification` criteria before declaring any deliverable certified.
