# Architecture

Canonical skills and package manifests are stored separately. The SDK builder reads their registries, validates identifiers and file paths, and stages each skill exactly once for Antigravity validation. Workspace installation copies only the validated skill content into the selected workspace.

Game Director routes requests through the capability registry. The tool mapping registry provides evidence for specific verified operations. The existing bridge supplies Unreal project identity, editor safety checks and operator review. The SDK does not implement its own Unreal write transport.

Upstream snapshots and component-level audit data stay in local storage. Public reports summarize evidence, open review items and reproducible checks.
