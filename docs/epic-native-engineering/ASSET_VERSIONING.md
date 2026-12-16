# Asset Version Management (`Git` Primary + Optional `Lore`)

## Policy

- **Primary VCS:** `Git` (verified present on workstation).
- **Optional Binary Asset Versioning (`R056` `lore-main.zip`, `MIT`, Epic Games, Inc. 2026):** Audited Rust workspace (`edition = "2024"`, `lore`, `lore-client`, `lore-capi`, `lore-chaos-client`, `lore-credential`).
- **No Auto-Migration Rule:** Existing SDK or Unreal projects are NEVER automatically migrated into Lore (`lore_auto_migrate: false` enforced in `NativeToolchainProbe`, currently `lore_available: false`).
