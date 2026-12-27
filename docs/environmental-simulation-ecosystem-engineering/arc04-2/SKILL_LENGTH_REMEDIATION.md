# Skill length remediation (ARC 04.2)

Baseline installed loader reported 24 body-length warnings (skill bodies over 24,000 bytes) and zero errors. ARC 04.2 remediated every warning by moving trailing top-level sections into references/extended-guidance.md with a pointer in the skill body. Content is preserved unchanged; relative links in moved sections were adjusted for the references/ location and reference_count was incremented.

| Skill | Studio | Before body bytes | After body bytes | Moved sections |
| --- | --- | ---: | ---: | --- |
| `ue-animation-system` | character-studio | 28295 | 21755 | 5.8 Animation Plugins, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-character-movement` | character-studio | 34328 | 21784 | Root Motion, Custom Gravity, NavMesh Walking, Key Properties, ACharacter API, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-gameplay-cameras` | character-studio | 34467 | 21686 | Gameplay Camera System, Custom Camera Node in C++, Debugging Cameras, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-input-system` | character-studio | 30301 | 22176 | Custom Triggers, Custom Modifiers, UI Input Mode, Debugging, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-mover` | character-studio | 34176 | 22429 | Backends and Networking, Reading State and Events, Integration Points, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-actor-component-architecture` | game-architect | 30309 | 22218 | Composition Patterns, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-blueprint-cpp-interop` | game-architect | 31735 | 22945 | Calling Blueprint from Native Code, Subsystems and Settings in Blueprint, Editor-Callable Functions, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-data-assets-tables` | game-architect | 30337 | 21769 | Asset Registry Queries, Data Registry, Project Settings, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-gameplay-framework` | game-architect | 34997 | 20644 | Damage without GAS, GameInstance, Sessions, Travel, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-gameplay-abilities` | gameplay-studio | 26931 | 21598 | Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-state-trees` | gameplay-studio | 29883 | 21362 | Component and AI Setup, Scheduled Tick, Mass Entity Integration, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-cpp-foundations` | unreal-core | 27528 | 22681 | Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-editor-tools` | unreal-core | 32700 | 21549 | Editor Modes, Asset Types Factories and Thumbnails, Asset Editor Toolkits, Data Validation, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-expert-toolkit` | unreal-core | 25329 | 22167 | 5. Top 5.8 traps (full list: `references/ue-5.8-traps.md`), 6. macOS specifics, References |
| `ue-game-features` | unreal-core | 32500 | 19591 | Init State System, Modular Component Bases, Project Policies and Observers, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-module-build-system` | unreal-core | 28557 | 23029 | Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-serialization-savegames` | unreal-core | 27646 | 21269 | Config, Settings, and File Formats, Deprecated — do not use, Common Mistakes, Related Skills, Streaming world restoration |
| `ue-audio-system` | visual-studio | 32160 | 22567 | Quartz Music Sync, Analysis, Subtitles, Platform Notes, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-materials-rendering` | visual-studio | 33161 | 21868 | Lumen and MegaLights, Substrate, Shadows, Anti-Aliasing and Custom Depth, Feature Level and Shader Platform, Global Shaders and Render Graph, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-niagara-effects` | visual-studio | 27381 | 22870 | Build Setup, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-sequencer-cinematics` | visual-studio | 29710 | 21413 | Movie Render Graph, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-ui-umg-slate` | visual-studio | 30117 | 22389 | Slate, Build.cs, Deprecated — do not use, Common Mistakes, Related Skills |
| `ue-procedural-generation` | world-studio | 31564 | 20977 | Splines, Noise and deterministic random, Deprecated — do not use, Common Mistakes, Related Skills, Advanced Geometry & Terrain Coordination (ARC 02) |
| `ue-world-level-streaming` | world-studio | 33206 | 22927 | HLOD, Level Streaming Persistence, World Subsystems and Cross-Level State, Deprecated — do not use, Common Mistakes, Related Skills, Advanced Geometry & Terrain Coordination (ARC 02) |

Result: 0 skill bodies exceed 24,000 bytes; all referenced references/extended-guidance.md files exist and relative links resolve. Recorded also in SKILL_INSTALLATION_MANIFEST.json.
