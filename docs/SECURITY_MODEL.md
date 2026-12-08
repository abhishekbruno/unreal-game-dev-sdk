# SDK security model

The workspace installer validates all destinations before copying. It rejects linked paths and existing unmanaged skills. Uninstallation accepts only folders containing the expected two files and checks the installed content against its recorded SHA-256. Package staging copies only registry-selected Markdown skills and manifests.

Upstream snapshots and generated raw evidence stay local. Component dispositions are preliminary. A keyword scan cannot authorize a script, certify a dependency, or establish redistribution terms.

Antigravity coordinates requests. The installed Unreal Antigravity Bridge owns editor identity checks and mutation authorization. The SDK skill packages register no new MCP servers. Use the exact bridge workflow for approval, dirty-state handling, execution and reconciliation. Generic Unreal scripting does not substitute for those guards.
