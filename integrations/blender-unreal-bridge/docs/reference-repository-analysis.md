# Reference Repository Analysis

Research date: 2026-12-28. Sources inspected: GitHub README, repository file trees, license files and
selected source files (fetched through the GitHub API), plus the local checkout of
`yi00it/blender-asset-mcp` in this workspace.

The goal of this research is **not** to merge repositories. It is to decide which components of
which project should be reused, adapted, rewritten clean-room, or avoided when building the
Antigravity–Blender–Unreal bridge inside the existing Antigravity SDK.

> The existing Antigravity environment already provides three things that take precedence over every
> reference repository: the **Blender Asset MCP** server in this workspace (the primary Blender
> automation surface), the **Unreal Engine MCP** exposed through `unreal-antigravity-bridge`
> (`InspectionGateway`, `OperatorReview`, `UnrealSession`) and the **Antigravity SDK**
> (`unreal-game-dev-sdk`: registry, skills, `uesdk` CLI/MCP, Unreal test harness). None of those are
> replaced, forked or duplicated.

---

## 1. Comparison at a glance

| # | Repository | URL | License (GitHub API) | Stars* | Main role | Reuse decision |
|---|---|---|---|---|---|---|
| 1 | Blender Asset MCP (`yi00it/blender-asset-mcp`) | https://github.com/yi00it/blender-asset-mcp | MIT | 0 | Blender MCP server + Blender add-on bridge, 126 typed tools, render/validate/export, checkpoints | **Primary base — kept and extended in place** |
| 2 | Blender For Unreal Engine Add-ons (`xavier150`) | https://github.com/xavier150/Blender-For-UnrealEngine-Addons | **GPL-3.0-or-later** | 2,768 | Batch export conventions, Unreal import-script generation, error checks, LOD/collision/socket conventions | **Patterns and conventions only — no code copied** (license) |
| 3 | DCC-MCP Unreal (`dcc-mcp/dcc-mcp-unreal`) | https://github.com/dcc-mcp/dcc-mcp-unreal | MIT | 15 | Unreal adapter, asset handoff planning, import persistence, skill→tool discovery | **Adapt patterns clean-room** (dependency/size reasons) |
| 4 | Unreal-Blender MCP (`tahooki/unreal-blender-mcp`) | https://github.com/tahooki/unreal-blender-mcp | **None declared** | 22 | Unified MCP server driving a Blender add-on and a UE Python HTTP plugin | **Architecture study only — do not copy** (no license) |
| 5 | mcp-blender (`DonLoquacious/mcp-blender`) | https://github.com/DonLoquacious/mcp-blender | MIT | 7 | Blender MCP server with async JSON-RPC TCP client, shader/geometry-node/animation tools, self-refinement loop | **Capability roadmap reference only** (port conflict, no gain) |
| 6 | Epic Games BlenderTools (`EpicGames/BlenderTools`) | https://github.com/EpicGames/BlenderTools | MIT | 3,486 | Send to Unreal / UE to Rigify add-ons: FBX export monkey-patching, validations, ingest via Unreal RPC | **Conventions reference; do not vendor** (Blender-add-on coupling, GPL-compatible but heavy) |
| 7 | Claude Blender Dev (`dani-aisystems/claude-blender-dev`) | https://github.com/dani-aisystems/claude-blender-dev | MIT | 0 | Spec-driven Blender scripts, per-target game budgets, `validate_asset.py`, reimport/pixel checks | **Adapt validation/budget concepts clean-room** |
| 8 | Official Blender Lab MCP (`projects.blender.org/lab/blender_mcp`) | https://projects.blender.org/lab/blender_mcp | not retrievable | – | Blender's own MCP experiment | **Not inspectable from this environment** (HTTP 403); recorded as gap |
| 9 | "Blender Game Asset Pipeline" | — | — | — | Named by the brief without a canonical repository | Not identified; concepts folded into the validator/profile design |

\* Star counts are a point-in-time GitHub API reading and are informational only.

The brief's "Blender for Unreal Engine Add-ons" (repo 2), "Blender Game Asset Pipeline" (repo 9),
"Epic Games BlenderTools" (repo 6) and `yi00it/blender-asset-mcp` (repo 1) are all covered above.

---

## 2. Per-repository findings

### 2.1 Blender Asset MCP — `yi00it/blender-asset-mcp` (PRIMARY BASE, local checkout)

**Main capabilities.** 126 typed MCP tools over a stdio MCP server (`server/blender_asset_mcp`) that
talks to a Blender 5.2+ extension ("AI Bridge", `blender_extension/`) over a localhost TCP,
newline-delimited JSON protocol (default `127.0.0.1:9876`). Tools cover scene inspection, objects,
transforms, meshes, modifiers, materials, textures, UVs, cameras, lighting, rendering to PNG,
checkpoints/undo, GLB/glTF/FBX/OBJ export, game-asset analysis/validation, LOD creation, box/convex
collision creation and a Python escape hatch.

**Relevant implementation files.**

- `server/blender_asset_mcp/app.py` — `MCPServer` instance and agent instructions.
- `server/blender_asset_mcp/client.py` — blocking TCP client (`send(action, timeout, **params)`),
  structured `{ok, error, error_type}` failures, `bridge_unreachable`, `timeout` handling.
- `server/blender_asset_mcp/paths.py` — workspace rules (`BLENDER_MCP_WORKSPACE`, default
  `~/blender-asset-mcp/workspace`, subdirs `previews/ checkpoints/ exports/ logs/ temp/`).
- `server/blender_asset_mcp/tools/export.py` — `export_glb`, `export_gltf`, `export_fbx`, `export_obj`,
  `list_exports`; all exports land in `<workspace>/exports`.
- `server/blender_asset_mcp/tools/validation.py` — `analyze_game_asset`, `validate_game_asset`,
  `create_lod`, `create_box_collision`, `create_convex_collision`.
- `blender_extension/handlers/exporting.py` — verified `bpy.ops.export_scene.fbx` / `.gltf` argument
  mapping; returns absolute `path`, `relative_path`, `file_size_bytes`, `triangle_count` (base),
  `material_count`, `objects`, axis settings.
- `blender_extension/handlers/assets.py` — read-only analysis payload (`triangle_count`,
  `evaluated_triangle_count`, `vertex_count`, `material_count`, `materials`, `images[]`,
  `bounds`, `issues{missing_uvs, unapplied_transforms, non_manifold, no_material}`, `objects[]`) and
  `validate_game_asset` constraints/errors/warnings.
- `tests/test_tools.py` — patterns for stubbing `send` and validating tool request shapes.

**Architecture worth keeping.** Socket threads never call `bpy`; every Blender call runs on the main
thread through a `bpy.app.timers` pump, named operations take checkpoints, structured errors, and
both sides independently enforce workspace path confinement.

**Limits found during inspection.**

- Export filenames are flat inside `<workspace>/exports`; there is no package/manifest/asset-library
  concept, no Unreal hand-off, no texturing export step and no profile budgets.
- `export_fbx(..., path_mode="COPY")` copies referenced texture files next to the FBX, but nothing
  collects, names, validates or records them in a manifest.
- `export_fbx` returns `triangle_count` of the un-evaluated mesh, while `analyze_game_asset`
  reports both base and evaluated counts — the pipeline must use the evaluated count for budgets.
- The Blender add-on targets **Blender 5.2+** (extension format); the SDK's verified Blender binary
  was 4.5.9 LTS. This is a real compatibility gap to resolve before live use (see §5).

**Decision.** Keep this repository as the one and only Blender MCP server. Build the asset library,
manifest, validation, export pipeline, Unreal handoff and feedback loop around its existing tools.
Do not add a second Blender server, do not replace its bridge, and do not change the wire protocol.

---

### 2.2 Blender For Unreal Engine Add-ons — `xavier150/Blender-For-UnrealEngine-Addons`

**Main capabilities.** Batch export of static meshes, skeletal meshes, animations (NLA/actions),
Alembic, collisions, sockets, splines and cameras from Blender to a UE-oriented folder tree, an
export-preflight error checker with explanations/auto-fixes, and generation of Unreal Python import
scripts.

**Relevant implementation files.**

- `blender_for_unrealengine/bfu_export/bfu_fbx_export.py` — wraps `export_scene.fbx`; explicit FBX
  options (`apply_unit_scale`, `apply_scale_options`, `axis_forward`, `axis_up`,
  `bake_space_transform`, `mesh_smooth_type`, `use_tspace`, `global_scale`).
- `blender_for_unrealengine/bfu_gltf_export.py` — parallel glTF export path.
- `blender_for_unrealengine/bfu_check_potential_error/bfu_check_list/types/*` — individual checks
  (unit scale, UV maps, armature scale/roots, shape keys, frame rate, vertex weights, object type,
  hierarchy modification risk…).
- `blender_for_unrealengine/bfu_import_module/asset_import_script.py` + `bfu_import_module/*` —
  splits exported metadata into `ImportAssetData.json` and generates/executes a UE Python import
  script with per-type modules (materials, LODs, skeletal mesh, Nanite, vertex colour, sequencer,
  lightmap, animations).
- `blender_for_unrealengine/run_unreal_import_script.py` — the engine-side runner loaded from the
  generated script.

**License.** GPL-3.0-or-later (verified in `LICENSE` and SPDX headers). Linking/copying code into this
MIT-licensed project would impose GPL obligations on the combined work. **No source code is copied.**
We adopt only unprotectable ideas/conventions (error-check-before-export, export metadata JSON,
generated UE import script, UE naming prefixes) and implement them independently.

**Dependency/compatibility concerns.** Entirely a Blender add-on built on internal `bpy` APIs with
broad Blender 2.8→5.x shims and its own JSON/binary import data format; it is not an MCP server and
assumes the add-on itself runs the export, while our architecture routes operations through the
existing Blender MCP.

**Features to adapt (as conventions):** preflight problem list with stable rule ids; grouping export
data into an explicit import description; UE axis/scale conventions (`-Z` forward, `Y` up, FBX unit
scale); `UCX_`/`UBX_`/`UCP_`/`USP_` collision naming; `_LODn` suffixes; socket naming; per-category
folder layout.

**Features not to copy:** all GPL source; the add-on UI/operators; its duplicate export wrapper; its
own Unreal HTTP/RPC transport.

---

### 2.3 DCC-MCP Unreal — `dcc-mcp/dcc-mcp-unreal`

**Main capabilities.** Unreal adapter for the DCC-MCP ecosystem: embedded Python or native sidecar,
skill packages (`SKILL.md` + `tools.yaml` → MCP tools), asset handoff planning, import persistence,
PIE telemetry, and interoperability with Epic's native Unreal MCP (`unreal-official-mcp` skill).

**Relevant implementation files.**

- `src/dcc_mcp_unreal/asset_handoff.py` — pure planning/verification contracts
  (`plan_handoff`, `verify_handoff`): builds a deterministic copy plan from a direct dependency
  graph, refuses overwrite, reports missing dependencies, verifies fresh observations against the
  plan.
- `src/dcc_mcp_unreal/import_persistence.py` — `import_snapshot(unreal, destination)` refuses to
  run when the destination holds unsaved dirty packages; `persist_import` saves only newly created or
  importer-dirtied packages within the destination and reports partial failure honestly.
- `src/dcc_mcp_unreal/` — `server.py`, `skills`, tool/skill runner, compatibility gating.
- `unreal/plugin/` — companion C++ plugin; `examples/blender_to_ue_lookdev` — look-dev flow.

**License.** MIT (with `NOTICE`/`TRADEMARKS.md`). Patterns are reusable with attribution; we
re-implement the two pure-Python ideas clean-room in our own naming rather than vendoring the
package (it brings `dcc-mcp-core`, a sidecar, a C++ plugin and its own gateway, all of which would
duplicate the existing Unreal MCP and SDK).

**Features worth adapting:** destination-scoped dirty-package guard; save-only-what-was-imported
persistence semantics; deterministic, fail-closed handoff plans; explicit "capability-gated"
version handling; generated look-dev/validation evidence.

**Features not to copy:** the DCC gateway/server, `dcc-mcp-core` dependency, its Unreal C++ plugin,
its own MCP tool namespace, or its "replace/extend Epic MCP" posture (we keep the existing Unreal
MCP as the only Unreal MCP).

---

### 2.4 Unreal-Blender MCP — `tahooki/unreal-blender-mcp`

**Main capabilities.** A single Python MCP server (`src/unreal_blender_mcp/server.py`, LangChain
tool definitions) that talks to a Blender add-on over a socket server and to a C++ Unreal plugin
`UEPythonServer` that opens an HTTP server inside the editor (`unreal_connection.py`, default
`localhost:8500`, `/status`, command endpoints).

**Relevant files.** `src/unreal_blender_mcp/unreal_connection.py`,
`src/unreal_blender_mcp/blender_addon*`, `UEPythonServer/Source/**`, `tests/test_connections.py`.

**License.** **No license file is declared** in the repository metadata → all rights reserved by
default. **No code may be copied or adapted.** Used purely as an architectural case study.

**Takeaways (ideas only).** A cross-application workflow needs (a) an explicit connection health
check before chained operations, (b) one coordinator that knows both sides, (c) consistent
request/response correlation across transports. Its weaknesses reinforce our design: direct HTTP
command execution in the editor without identity checks or an allowlist is exactly what the existing
`unreal-antigravity-bridge` gateway avoids; a brand-new Unreal plugin + server is what the brief
forbids duplicating.

---

### 2.5 mcp-blender — `DonLoquacious/mcp-blender`

**Main capabilities.** FastMCP server + Blender add-on with an async JSON-RPC 2.0 TCP client
(`src/mcp_blender/blender_client.py`, default `127.0.0.1:9876`), modular tool files
(scene/objects/materials/modifiers/animation/render/export/external), ComfyUI AI-texture hooks,
a test suite (`tests/test_server.py`, `tests/test_tools.py`, `tests/blender_integration_test.py`),
and a "self-refinement loop" (render → look → fix).

**Relevant files.** `src/mcp_blender/blender_client.py` (pending-request futures, lock),
`src/mcp_blender/tools/export.py`, `addon/blender_mcp_addon/socket_server.py`,
`addon/blender_mcp_addon/validation.py`.

**License.** MIT.

**Compatibility concern.** Defaults to the **same port 9876** as the existing Blender Asset MCP and
installs a second Blender add-on that cannot run alongside it. Replacing or adding it would violate
the brief and produce port/bridge conflicts.

**Decision.** Do not add it. Its extra domains (animation, geometry nodes, shader graphs) are future
capability candidates reachable through the existing `execute_blender_python` escape hatch or future
extensions of the existing add-on — never through a second server. The render-review loop already
exists in the primary base.

---

### 2.6 Epic Games BlenderTools — `EpicGames/BlenderTools`

**Main capabilities.** "Send to Unreal" (Send2UE) and "UE to Rigify" Blender add-ons: asset
gathering, extension points, FBX export via a monkey-patched Blender FBX exporter (`SCALE_FACTOR =
100`, world-origin adjustment), pre-export validations, and ingest into Unreal through an Unreal
Python RPC dependency (`send2ue/dependencies/rpc`).

**Relevant implementation files.** `send2ue/core/export.py`, `send2ue/core/ingest.py`,
`send2ue/core/io/fbx.py`, `send2ue/core/validations.py`, `send2ue/core/extension.py`,
`send2ue/resources/setting_templates/`, `ue2rigify/`.

**License.** MIT (Epic Games). Reusable with notice, but the code is deeply coupled to Blender's
internal `io_scene_fbx` add-on module (it loads and monkey-patches private functions per Blender
version) and to an in-Blender remote-execution dependency. Vendoring would create a maintenance
burden tied to Blender releases and duplicate the existing MCP.

**Features worth adapting (conventions only):** named export setting templates; validation-before-
export checklist; explicit extension hooks around pre/post export and import (mirrored in our
pipeline as hook points); collection/folder-driven Unreal organisation; sockets creation after
import.

**Not copied:** the FBX monkey-patch, the RPC transport, the add-on operators/UI, `ue2rigify`.

---

### 2.7 Claude Blender Dev — `dani-aisystems/claude-blender-dev`

**Main capabilities.** Spec-driven, reproducible Blender scripts with Claude Code skills
(`.claude/skills/blender-asset-pipeline`, `-render-review`, `-live`), a library of procedural
modelling scripts, per-target export presets (`scripts/exports/presets.py`), and a validation suite:
`scripts/validation/validate_asset.py` (PASS/WARN/FAIL rules against triangle/material/UV budgets and
naming prefixes such as `SM_`, `SK_`, `UCX_`), `reimport_check.py`, `pixel_check.py`,
`scan_frames.py`, `safe_paths.py`, `bl_args.py`.

**License.** MIT.

**Features worth adapting (clean-room):** one-rule → PASS/WARN/FAIL result records with details;
target/budget profiles separate from validation logic; re-import checks after export; explicit safe
path helper; "state the caveats plainly" reporting style. These directly inform our
`profiles.py`, `validators.py` and profile-driven export readiness.

**Not copied:** its Claude-specific skill layout, Blender-script collection, or any code.

---

### 2.8 Official Blender Lab MCP — `projects.blender.org/lab/blender_mcp`

The project page returned **HTTP 403** to this environment (both the web-fetch tool and a direct
request), so its source could not be inspected. It is recorded as an unresolved research gap. Our
design mitigates the risk by keeping Blender communication behind the existing bridge protocol
(which the primary base already implements and tests), so an official Blender MCP could later be
wrapped by another `BlenderGateway` implementation without touching the pipeline core. No claims
are made about its licence, tools or compatibility.

---

## 3. Architecture comparison

| Concern | Blender Asset MCP (existing) | BFUE add-on | DCC-MCP Unreal | Unreal-Blender MCP | mcp-blender | Epic BlenderTools | Claude Blender Dev | **Chosen for this bridge** |
|---|---|---|---|---|---|---|---|---|
| Blender transport | TCP JSON lines to Blender 5.2+ extension, main-thread queue | in-process `bpy` operator | – | TCP/socket to add-on | TCP JSON-RPC 2.0 (same port 9876) | in-process `bpy` + Unreal RPC | headless `blender -b -P` / MCP | **Existing Blender Asset MCP** |
| Unreal transport | – | generates script run inside UE | own sidecar/C++ plugin + Epic MCP bridge | own C++ plugin HTTP server | – | Unreal RPC | – | **Existing Unreal MCP gateway only** |
| Preflight validation | `analyze_game_asset`, `validate_game_asset`, LOD/collision tools | ~30 dedicated checks incl. armature | capability gating, freshness checks | basic | `validation.py` | `validations.py` checklist | `validate_asset.py` PASS/WARN/FAIL | **Existing tools + profile-driven aggregation** |
| Export description | flat files in `workspace/exports` | `ImportAssetData.json` + generated `asset_import_script.py` | handoff plan from dependency graph | direct calls | direct export tools | asset data dict + extensions | presets | **Versioned manifest + `*.unreal_import.json` + generated UE Python** |
| Unreal import safety | n/a | script-based | dirty-package snapshot, destination-scoped save | none | n/a | RPC | n/a | **dirty-package guard + destination-scoped saves**, routed via existing Unreal MCP where allowed |
| Duplicate/idempotency | overwrite flag | overwrite prompts | dependency baseline diff | none | overwrite flag | overwrite prompts | fingerprint presets | **source fingerprint + import status check** |
| Feedback | render-preview loop | error checker | verification contracts | none | render loop | validation | reimport check | **bounded feedback loop with issue ownership** |

**Resulting strategy ("selected implementations"):**

1. **Blender automation & visual review:** existing Blender Asset MCP (repo 1), extended with a
   pipeline layer. No new Blender server.
2. **Export conventions:** BFUE (repo 2) patterns — naming, preflight rule ids, generated Unreal
   import description — re-implemented clean-room (GPL).
3. **Unreal safety & handoff planning:** DCC-MCP Unreal (repo 3) patterns — dirty-package guard,
   destination-scoped persistence, deterministic plans — re-implemented in our own module and
   executed only through the existing Unreal MCP / an explicitly generated Unreal Python script.
4. **Cross-application coordination:** repo 4 ideas (health check before chaining, single
   coordinator) without its code (unlicensed) or its second Unreal plugin.
5. **Validation budgets:** repo 7's PASS/WARN/FAIL model + quality profiles (prototype, standard,
   high, cinematic) added on top of repo 1's measurements.
6. **Epic BlenderTools (repo 6) & mcp-blender (repo 5):** reference only; neither is vendored.

---

## 4. Dependency and compatibility report

| Component | Requirement / finding | Impact |
|---|---|---|
| Python (MCP server side) | Existing project requires Python ≥ 3.10; host has 3.12.10, `mcp` 2.4.0, `pytest` available | New pipeline core uses **standard library only** and existing package modules; no new runtime dependencies |
| Blender Asset MCP | Blender **5.2+** extension (`blender_manifest.toml`), bridge port 9876 | Live Blender execution is **BLOCKED** — Blender is not installed on this host (`uesdk assets blender-check` → `installed: false`, no `blender` on PATH) |
| Blender version skew | The Antigravity SDK previously verified **Blender 4.5.9 LTS**; the primary base needs **5.2+** | Before live use, install a supported Blender 5.2+ build (or add a 4.5 compatibility layer to the add-on as a separate, reviewed change). Not done automatically |
| Unreal Engine | UE **5.8.4** installed locally (`Build.version` CL 58902052) | Engine present, but **no editor running**, no non-template project verified, no live MCP endpoint available → Unreal execution **UNVERIFIED** |
| Existing Unreal MCP | `unreal-antigravity-bridge` `InspectionGateway` is **fail-closed read-only** for generic tool calls; `READ_TOOLS` has no import tool; writes go through `OperatorReview` scene plans / `MutationPlan` | Import cannot be pushed through the existing gateway today. Pipeline probes capabilities, never bypasses the gateway, emits an operator-ready import request + generated UE Python script, and reports the exact blocker |
| SDK Unreal import precedent | `benchmarks/industrial-realism/scripts/import_blender_assets.py` in the SDK already proved `unreal.AssetImportTask` + `FbxImportUI` import in UE 5.8.4 headlessly | Our generated Unreal script follows that verified API shape; the pipeline itself never executes the editor unattended |
| Antigravity CLI | `agy` 1.6.4 installed; plugins `unreal-antigravity-bridge`, `unreal-sdk-specialists` enabled | New plugin must pass `agy plugin validate`; tool names are prefixed `mcp_<plugin>_<server>_` and capped at 64 chars → plugin name kept short (`blender-bridge`, server `blender`, 27-char prefix) |
| SDK (`unreal-game-dev-sdk`) | Rust `uesdk` CLI/MCP, 207 skills, registry, `antigravity/` plugin packaging | We integrate as a sibling Antigravity plugin + registry-compatible skill; we do **not** modify Rust crates, the SDK registry, or the `uesdk` binary |
| Port 9876 | Both the primary base and `mcp-blender` default to 9876 | Do not co-install mcp-blender; existing MCP is the sole owner |
| Build tooling | Rust toolchain present; not needed | No Rust changes → no rebuild required |

## 5. License compatibility report

| Repository | License | Can copy code into this MIT project? | What we do |
|---|---|---|---|
| `yi00it/blender-asset-mcp` | MIT (this repository) | Yes (own code) | Extend in place; keep copyright header in `LICENSE` |
| `xavier150/Blender-For-UnrealEngine-Addons` | GPL-3.0-or-later | **No** (copyleft would relicense the combined work) | Clean-room reimplementation of conventions; attribution note only |
| `dcc-mcp/dcc-mcp-unreal` | MIT | Yes with notice | Re-implement key safety patterns clean-room; no vendoring |
| `tahooki/unreal-blender-mcp` | None declared | **No** (all rights reserved) | Ideas only |
| `DonLoquacious/mcp-blender` | MIT | Yes with notice | Not used |
| `EpicGames/BlenderTools` | MIT (`LICENSE.md`) | Yes with notice | Not vendored; conventions only |
| `dani-aisystems/claude-blender-dev` | MIT | Yes with notice | Concepts only |
| Official Blender Lab MCP | Unknown (unreachable) | **No** | Not used |

No third-party source code is copied into this repository. All new modules are original work
implementing patterns documented above. The existing `THIRD_PARTY_NOTICES`-style attribution for the
Antigravity plugins stays with those plugins and is untouched.

---

## 6. Reusable functionality list (what this implementation actually takes)

| From | Pattern adopted | Where it lands |
|---|---|---|
| Repo 1 | Existing `send()` tool surface, export/analyze/validate/LOD/collision actions, workspace confinement, structured `{ok,error_type}` results | `pipeline/blender_gateway.py`, `pipeline/pipeline.py`, `tools/pipeline.py` |
| Repo 2 | Preflight rule ids; UE naming (`SM_`, `T_`, `MI_`, `UCX_`, `_LODn`); export metadata JSON → generated UE Python import script; UE FBX axis/unit settings (`-Z` forward, `Y` up) | `pipeline/validators.py`, `pipeline/naming.py`, `pipeline/unreal_import.py` |
| Repo 3 | Destination-scoped persistence, refuse dirty packages, deterministic plan/verify with no overwrite guessing | Generated Unreal script (`_assert_destination_clean`, `_save_owned_assets`) + `pipeline/unreal_import.py` |
| Repo 4 | Health probe before chained operations; one coordinator with explicit transport errors | `pipeline/pipeline.py`, `pipeline/unreal_gateway.py` |
| Repo 7 | PASS/WARN/FAIL rule records, per-target budgets, re-import verification framing | `pipeline/profiles.py`, `pipeline/validators.py`, `pipeline/feedback.py` |
| Repo 6 | Extension hooks (pre/post export, pre/post import) as explicit pipeline hook points | `pipeline/pipeline.py` hook callbacks |
| SDK precedent | `AssetImportTask` + `FbxImportUI` + `StaticMeshReductionOptions` + convex collision fallback shape | `pipeline/unreal_import.py` generated script template |

## 7. Features explicitly not copied or built

- No second Blender MCP server, add-on, socket protocol, or second Blender add-on.
- No replacement, fork, bypass, or second Unreal MCP/plugin; no direct editor HTTP command server.
- No GPL code from BFUE; no code from the unlicensed `unreal-blender-mcp`.
- No automated Nanite enablement, no automatic Blender installation, no unattended editor launch.
- No Rust/`uesdk` mutation, no SDK registry rewrite, no overwriting of installed Antigravity plugins.
