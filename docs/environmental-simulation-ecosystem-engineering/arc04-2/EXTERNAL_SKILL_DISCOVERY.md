# External skill discovery (ARC 04.2)

Eight independent candidate repositories were discovered through repository search, cloned into gitignored `.local/arc04-skill-discovery` and inspected for licence, SKILL.md structure, Unreal applicability and environmental-specialist overlap.

| Candidate | Commit | Licence observed | SKILL.md count | Decision | Summary |
| --- | --- | --- | ---: | --- | --- |
| mrSutivu/Unreal-Engine-5-C-Expert-Skills | `b48c4902c1ed` | MIT? none found (no LICENSE file) | 0 | REJECTED | 132 plain Markdown C++ tip files; no SKILL.md frontmatter and no licence file found. Not an environmental specialist source; no text adapted. |
| DragonKingIO/ai-game-dev-assistant | `13db5af6a502` | MIT | 1 | ACCEPTED_REFERENCE_ONLY | One ai-game-studio skill plus CLI/Colab cloud workflows; acceptance-matrix staging reviewed as workflow reference only. Cloud/Colab path excluded by zero-cost local policy; no environmental specialist depth. |
| emrewyt/apex-re | `69403acea221` | MIT | 1 | REJECTED | Binary reverse-engineering/decompilation skill; out of scope for environmental engineering and carries dual-use security sensitivity. Not adopted. |
| abhishekbruno/unreal-game-dev-sdk | `c259e8047e9c` | MIT (fork of this SDK) | 200 | ALREADY_COVERED | Clone at f259/HEAD commit c259e80 duplicates this SDK's own skills; no new upstream material. |
| AdaSeraph/agy-ue-studio | `484df98b9ae3` | MIT (includes third-party notices) | 212 | ACCEPTED_REFERENCE_ONLY | Large Antigravity UE plugin (212 SKILL.md incl. terrain-data/landscape editor automation). Terrain skills rely on server-side Mapbox tiles and API tokens; zero-cost native landscape/geospatial guidance already covered. Consulted as reference only; no scripts executed. |
| liuli-zsl/antigravity-unreal-engine-skills | `de9b980d33d4` | MIT (Epic-derived) | 4 | ALREADY_COVERED | Antigravity plugin wrapping Epic's UE 5.8/5.9 MCP skills; overlaps SDK native bridge and Epic reference review already recorded. |
| Ezyrath/antigravity-skills | `c7f8e55fc710` | MIT | 7 | ACCEPTED_REFERENCE_ONLY | Curated generic Antigravity skills incl. UE compile/headless test runbook and MCP guide; corroborates headless fixture procedure only, no environmental specialist content. |
| HY031116/unreal-antigravity-acp | `5f97cb1efd30` | No LICENSE file found | 1 | REJECTED | Connects Antigravity CLI to UE 5.9 Custom ACP; out-of-version (5.9) and unlicensed; managed bridge remains the supported path. |

## Findings

- No independent candidate supplied new environmental specialist content suitable for adaptation. AdaSeraph/agy-ue-studio has broad Unreal editor automation including landscape/terrain helpers, but its terrain data flow depends on server-side Mapbox tiles and API credentials, conflicting with the zero-cost local policy; it is reference-only.
- abhishekbruno/unreal-game-dev-sdk is a clone of this SDK at the ARC 04.1 release commit (c259e80) and is already covered.
- Ezyrath/antigravity-skills and liuli-zsl/antigravity-unreal-engine-skills corroborate UBT/headless-runbook and MCP patterns already covered by SDK tools and Epic reference review.
- emrewyt/apex-re (binary reverse engineering) and HY031116/unreal-antigravity-acp (UE 5.9 ACP, no licence file) were rejected on scope, version and licence grounds.
- mrSutivu/Unreal-Engine-5-C-Expert-Skills has no licence file and plain markdown C++ tips without SKILL.md frontmatter; rejected.
- No candidate scripts were executed and no candidate files were copied into tracked paths.
