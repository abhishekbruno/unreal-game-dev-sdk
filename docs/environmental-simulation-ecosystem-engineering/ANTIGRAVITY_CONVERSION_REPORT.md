# Conversion

Accepted knowledge was rewritten as original engineering guidance with bounded triggers, UE 5.8.4 checks, cross-skill handoffs and verification procedures. Scenario Unreal World Building contributes the World Partition and PCG validation pattern. Blender Vegetation Artist contributes an offline canopy-LOD and atlas workflow. Existing Unreal procedural content generation guidance is reused from the SDK. No upstream skill scripts or IDE registration files were imported.

The installation manifest records exact canonical paths and scope. The SDK generates the Antigravity plugin through the existing workspace installer, then installs it through the native Antigravity plugin CLI. The master skill stays in the existing managed global skill directory. [Manifest](SKILL_INSTALLATION_MANIFEST.json)
