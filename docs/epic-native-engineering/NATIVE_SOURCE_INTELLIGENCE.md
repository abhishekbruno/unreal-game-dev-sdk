# Native Unreal Source Intelligence & Local FTS5 Index

## Indexed Target (`D:\UE_5.8` — Unreal Engine `5.8.4`)

Executed via `unreal/Python/native_source_index.py` (stdlib `sqlite3` FTS5) and `crates/sdk-unreal-adapter/src/native_source.rs`:

- **SQLite FTS5 Index Stats:**
  - `.Build.cs` Modules Indexed: `755` (`722` counted by Rust directory walk)
  - `.uplugin` Descriptors Indexed: `894` (`894` counted by Rust directory walk)
  - Public `.h` Headers Scanned (bounded for 16 GB RAM): `12000`
  - Public `UCLASS`/`USTRUCT`/`UENUM` Symbols Indexed: `6415`
  - Sample Verified FTS5 Lookup: `CharacterMovementComponent` -> `UCharacterMovementComponent` (`Engine\Source\Runtime\Engine\Classes\GameFramework\CharacterMovementComponent.h`)

## Domain Module Breakdown (Rust `discover_engine_modules_and_plugins`)
- `audio`: `37`
- `character`: `12`
- `core`: `7`
- `environment`: `5`
- `gameplay_ai`: `16`
- `multiplayer`: `8`
- `other`: `590`
- `physics`: `18`
- `rendering`: `29`

## Storage Security Rule

The SQLite database (`.local/resource-vault/indexes/ue584_native_index.sqlite`) is excluded via `.gitignore` (`/.local/`, `*.sqlite`). Zero Unreal Engine EULA source headers are uploaded or committed.
