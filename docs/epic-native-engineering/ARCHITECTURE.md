# Epic Native Engineering Architecture

## Control & Execution Flow

```text
Authorized Source Archives (57 ZIPs in gitignored .local/resource-vault/)
        ↓
SHA-256 Deduplication & License Gate (55 unique hashes; 17 restricted/quarantined)
        ↓
Google Antigravity Skill Library (172 skills / 257 capabilities across 8 studios)
        ↓
Rust Orchestration & Safety Plane (uesdk CLI + rmcp MCP Server)
  ├── sdk-core (12-tier SkillIntelligenceLevel & 13-tier VerificationLevel)
  ├── sdk-unreal-adapter (Build.version, .Build.cs, .uplugin, MetaHuman stack, log diagnostics)
  ├── sdk-rendering (Isolated Windows SDK dxc.exe HLSL SM6 validation)
  └── sdk-capabilities (Installed-only dynamic multi-domain routing)
        ↓
Local Application & Bridge Layer
  ├── D:\UE_5.8 (Unreal Engine 5.8.4 + unreal-antigravity-bridge loopback 127.0.0.1)
  ├── Blender 4.5.9 LTS (blender_character_rig.py + blender_tools_adapter.py overwrite guard)
  └── SQLite FTS5 Indexer (unreal/Python/native_source_index.py -> gitignored index)
```

## Public Usability Without Private Engine Source

All public skills, Rust handlers, DXC shader compilation checks, Blender FBX guards, and bridge workflows execute independently using only public Unreal Engine APIs and any user-installed Unreal Engine 5.8+ binaries. Local source indexing under `.local/resource-vault/indexes/` is strictly optional.
