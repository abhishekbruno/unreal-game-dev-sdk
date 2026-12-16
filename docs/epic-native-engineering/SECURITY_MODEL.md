# SDK Security Model & Publication Controls

1. **Loopback-Only Unreal MCP Bridge:** Rejects non-loopback bindings (`0.0.0.0`, `::`, LAN IPs); permits only `127.0.0.1` / `localhost`.
2. **Canonical Workspace Boundary:** `.uproject` identity verification prevents mutating unintended open Editor instances or files outside the active workspace.
3. **Dirty-World & Non-Overwrite Protection:** Guarded mutations require `operator_approved=true`; `blender_tools_adapter.py` refuses overwriting existing FBX destinations without `--allow-overwrite`.
4. **Safe Archive Extraction:** Rejects `..` path traversal, colons, drive prefixes, and symbolic links (`S_ISLNK`).
5. **Pre-Publication Repository Hygiene:** Automated tests (`tests/test_epic_native_engineering.py`) verify zero secrets, zero private Google Drive file URLs, zero machine-specific user paths, zero `.zip`/`.sqlite`/`.uasset`/`.pdb` files, and zero UE EULA headers inside tracked documentation/code.
