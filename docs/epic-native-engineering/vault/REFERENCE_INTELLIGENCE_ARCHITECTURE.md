# Reference Intelligence Architecture (16-Department Vault)

The local reference vault under gitignored `.local/resource-vault/` organizes all 57 archives across 16 canonical department folders (`01-native-unreal` through `16-sdk-baseline`) alongside `indexes/`, `manifests/`, `licenses/`, and `quarantine/`.

Progressive discovery ensures agents never load the entire 57-archive corpus into context:
1. `uesdk native route --prompt "<intent>"` selects only matching installed skills.
2. `native_source_index.py --query <symbol>` retrieves bounded SQLite FTS5 results (`< 100 MB` RAM).
3. Public repo documentation omits proprietary code, private Google Drive URLs, and personal machine paths.
