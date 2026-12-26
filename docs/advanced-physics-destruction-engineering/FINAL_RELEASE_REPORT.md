# ARC 03 release report

The SDK inventory grew from 180 to 190 Antigravity skills and from 285 to 294 capabilities. ARC 03 adds ten gameplay studio specialists and strengthens six existing skills. The SDK registers six executable offline physics MCP tools and three knowledge-only native authoring handoffs. [Capability matrix](CAPABILITY_INTEGRATION_MATRIX.md)

Seven pinned agent-skill repositories yielded 613 listed paths. Thirty packages were inspected. Five contributed research to original SDK guidance, ten were retained without incorporation, and fifteen were rejected. The verified receipt covers 104 selected files. Eighteen engineering reference repositories are recorded separately. [Scorecard](EXTERNAL_SKILL_SCORECARD.md) Â· [Installation and provenance manifest](SKILL_INSTALLATION_MANIFEST.json) Â· [Engineering references](RESOURCE_ACCEPTANCE_DECISIONS.md)

The canonical sources live under `studios/<studio>/skills/<name>/` and the SDK installed all 190 skills under `.agents/skills/<name>/` in a disposable workspace. All 16 ARC packages and companions matched their source files. Antigravity discovered all 190 entries. Strict validation passed on the ARC packages. The full collection had 24 existing body-length warnings and zero errors. The release CLI selected the expected installed specialist for all 12 required prompts. [Routing evidence](ROUTING_VERIFICATION.md)

| Check | Result |
| --- | --- |
| `cargo fmt --check` | Pass |
| `cargo clippy --workspace --all-targets -- -D warnings` | Pass |
| `cargo test --workspace` | 96 passed, including 14 physics tests |
| `cargo build --release` | Pass |
| `python -m pytest -q tests` | 53 passed |
| `uesdk skills validate` | 190 skills and 294 capabilities, valid |
| Native UE 5.8.4 disposable fixture | Collision profile and bounds readback passed. Runtime trace hit assertion did not pass. |

The skills are L2 guidance, offline tools and specialist routing are L3, and the bounded native readback is L4 only for its observed configuration. Production behavior and performance remain unverified. [Physics verification](PHYSICS_VERIFICATION.md) Â· [Maturity and limitations](LIMITATIONS.md)

The publication review found no credentials matching the staged scan patterns and no vault dumps, private Unreal assets, or imported executable files in the release diff. Reviewed upstream command examples remained vault-local. The Rust lockfile adds the internal physics crate with existing dependencies. Ironvale and production projects were not modified. Additional expenditure was â‚¹0.
