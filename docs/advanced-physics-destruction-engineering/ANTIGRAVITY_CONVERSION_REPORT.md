# Conversion and activation

The SDK delivers original Agent Skills Markdown with small, task-scoped references. The installation manifest maps each accepted research input to a specific SDK skill. The SDK installer copies managed packages, including their references, to `.agents/skills/<name>/` in the target workspace. The installer refuses collisions with unmanaged skills and edited managed entrypoints.

Epic's in-editor agent/toolset model provides an integration pattern. Unreal editor tools operate against engine and project state. The Antigravity harness discovers local Agent Skills and the SDK Rust router selects specialists by prompt. Native mutations go through the existing guarded bridge with operator approval. Imported IDE metadata from other harnesses was not installed. See [routing evidence](ROUTING_VERIFICATION.md) and the [installation manifest](SKILL_INSTALLATION_MANIFEST.json).
