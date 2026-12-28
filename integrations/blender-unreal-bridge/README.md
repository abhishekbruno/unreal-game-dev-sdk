# Blender–Unreal AI Bridge (`blender-unreal-ai-bridge`)

**An MCP server for building game assets in Blender, validating them against engine budgets, rendering visual previews, and handing them off to Unreal Engine.**

Built by extending the MIT-licensed [Blender Asset MCP](https://github.com/yi00it/blender-asset-mcp) with an additive Blender → Unreal asset pipeline, Antigravity plugin packaging, and guarded Unreal import scripting.

Most Blender MCP servers give an AI agent a remote control. This one also gives
it a way to check its work. The agent models, textures and lights an asset,
calls `render_preview`, looks at the image, and fixes what is wrong. It then
checks the asset against your engine budgets and exports GLB/FBX. It works in
**your running Blender session**, so you can watch every step and take over at
any point.

- **135 typed MCP tools**: 126 covering scene, objects, transforms, meshes,
  modifiers, materials, textures, UVs, cameras, lighting, rendering,
  checkpoints, export, validation, collision and LODs, plus a Python escape
  hatch for everything else, and **9 additive `pipeline_*` tools** for the
  Blender → Unreal handoff (profile validation, FBX/GLB packaging with manifest
  and fingerprint, import planning, Unreal MCP request, report verification and
  a bounded correction loop).
- **Antigravity-native plugin.** `antigravity/blender-bridge/` packages the
  existing server as an Antigravity plugin with a `blender-asset-specialist`
  skill and safety rules; it reuses the existing Unreal MCP and never replaces
  or bypasses it. See [docs/blender-unreal-pipeline.md](docs/blender-unreal-pipeline.md)
  and [docs/testing-status.md](docs/testing-status.md) for what is verified and
  what is not.
- **Checks its own work.** `render_preview` and `render_turntable` do real
  renders and return images the agent can open. The built-in agent
  instructions tell it never to call an asset finished until it has viewed a
  render.
- **Game-ready output.** `analyze_game_asset` and `validate_game_asset` check
  triangle, vertex and material budgets, size, UVs, applied transforms, n-gons
  and manifold geometry. `create_lod` generates LOD chains and the collision
  tools create `UCX_` colliders. It exports to GLB, glTF, FBX and OBJ.
- **Safe to leave running.** Named operations take a checkpoint before they
  start, so a failed attempt can be rolled back. Checkpoints never overwrite
  your `.blend`, all writes stay inside one workspace folder, and the bridge
  listens on localhost only, with an optional access token.
- Works with any MCP client: Claude Code, Claude Desktop, Cursor, and others.

## Requirements

| | |
|---|---|
| Blender | **5.2 or newer** (Blender extension format for `ai_bridge`) |
| Unreal Engine | **5.x** (optional, with Python Editor Script Plugin enabled for generated import scripts) |
| Python | 3.10+ for the MCP server (separate from Blender's own Python) |
| MCP SDK | `mcp>=2.2` (installed automatically) |
| OS | Windows, macOS, Linux |

---

## Installation

### 1. Install the Blender add-on

Build or download `ai_bridge.zip` from the
[latest release](https://github.com/abhishekbruno/blender-unreal-ai-bridge/releases/latest),
then in Blender: **Edit → Preferences → Add-ons → ⌄ → Install from Disk…** and
choose the zip. Make sure **AI Bridge** is enabled.

From a clone you can copy the add-on straight into Blender's extensions folder
or build `ai_bridge.zip`:

```bash
python scripts/install_extension.py          # add --blender-version 5.3 etc. if needed
python scripts/install_extension.py --zip-only   # just build ai_bridge.zip
```

### 2. Start the Blender bridge

In the 3D viewport press **N**, open the **AI Bridge** tab and click **Start
Bridge**. To have it start with Blender, tick **Start bridge when Blender
loads** in the add-on preferences.

### 3. Connect your MCP client

The quickest way to run the server is [uv](https://docs.astral.sh/uv/). There
is nothing to clone:

```bash
uvx --from git+https://github.com/abhishekbruno/blender-unreal-ai-bridge blender-asset-mcp
```

**Claude Code**

```bash
claude mcp add blender -- uvx --from git+https://github.com/abhishekbruno/blender-unreal-ai-bridge blender-asset-mcp
```

**Claude Desktop** (`claude_desktop_config.json`) / **Cursor** (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/abhishekbruno/blender-unreal-ai-bridge", "blender-asset-mcp"]
    }
  }
}
```

**OpenCode** (`opencode.json`, see [`examples/opencode.json`](examples/opencode.json))

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "blender": {
      "type": "local",
      "command": ["python", "/absolute/path/to/blender-unreal-ai-bridge/server/server.py"],
      "environment": {
        "BLENDER_MCP_WORKSPACE": "/absolute/path/to/workspace",
        "BLENDER_MCP_PORT": "9876"
      },
      "enabled": true,
      "timeout": 240000
    }
  }
}
```

<details>
<summary>Running from a clone instead of uvx</summary>

```bash
git clone https://github.com/abhishekbruno/blender-unreal-ai-bridge.git
cd blender-unreal-ai-bridge
python -m venv .venv
# Windows: .venv\Scripts\python -m pip install -e .
# macOS/Linux:
.venv/bin/python -m pip install -e .
```

Then point your client at the venv's `blender-asset-mcp` executable
(`.venv/Scripts/blender-asset-mcp.exe` on Windows, `.venv/bin/blender-asset-mcp`
elsewhere), or at `python server/server.py`.
</details>

### 4. Unreal Engine setup (optional handoff)

The pipeline never creates, installs, or replaces an Unreal MCP server and never
launches Unreal Engine unattended. To import packaged assets into Unreal Engine 5.x:

1. Enable **Python Editor Script Plugin** (and **Editor Scripting Utilities**) in
   your Unreal project.
2. **Option A — With an existing stdio Unreal MCP gateway:** set
   `BLENDER_ASSET_UNREAL_MCP_COMMAND` (and optional `_ARGS` / `_TIMEOUT`, or
   configure `unreal` in `pipeline_config.json`; see
   [`examples/pipeline_config.json`](examples/pipeline_config.json)). Calling
   `pipeline_request_unreal_import` will probe `tools/list` and invoke an
   allowlisted import tool if exposed. Fail-closed read-only gateways return
   `blocked_by_gateway`.
3. **Option B — Operator script execution:** leave the Unreal gateway unset (or
   after `not_configured` / `blocked_by_gateway`), then run the generated script in
   the Unreal Editor Output Log / Python console:
   ```text
   py "<library_root>/Assets/<Category>/<asset>/Manifests/<asset>.unreal_import.py"
   ```
   Then call `pipeline_record_import_result` to verify the written
   `<asset>.unreal_report.json` against the manifest fingerprint.

### 4. Try it

Ask your agent something like:

> Build a low-poly wooden crate for a mobile game, under 500 triangles, with a
> worn wood material. Render it from a few angles, fix anything that looks off,
> validate it and export it as GLB.

To check the bridge without an agent, run
`python scripts/smoke_test.py`. It creates a temporary `SMOKETEST_Cube`,
renders it, deletes it and confirms the scene is back to how it was.

### Antigravity configuration & plugin

The `blender-bridge` Antigravity plugin (`antigravity/blender-bridge/`) bundles
this same server and adds the `blender-asset-specialist` skill and
`blender-pipeline-safety` rule. Stage and validate it first; `--install` only runs
after `agy plugin validate --strict` passes:

```bash
python scripts/stage_antigravity_plugin.py            # -> build/antigravity/blender-bridge
python scripts/stage_antigravity_plugin.py --install  # optional: agy plugin install <staged>
```

For standalone Antigravity MCP client configuration without plugin staging, see
[`examples/antigravity-mcp-config.json`](examples/antigravity-mcp-config.json).

The plugin declares one MCP server (`blender`) that launches
`${PLUGIN_ROOT}/scripts/run_server.py`. It requires `python` (3.10+) with
`mcp>=2.2` on PATH. It does not install Blender or Unreal and does not add a
second Unreal MCP.

### Configuration

| Environment variable (MCP server) | Default | Purpose |
|---|---|---|
| `BLENDER_MCP_WORKSPACE` | `~/blender-asset-mcp/workspace` | Where previews, checkpoints and exports go |
| `BLENDER_MCP_TOKEN` | *(unset)* | Must match the add-on's **Access token**, if you set one |
| `BLENDER_MCP_PORT` | `9876` | Bridge port |

Set environment variables in your client's config, e.g. `"env": {"BLENDER_MCP_TOKEN": "..."}`
in the JSON above, or `claude mcp add -e BLENDER_MCP_TOKEN=... blender -- ...`.

Optional pipeline settings (all have defaults; see
[docs/blender-unreal-pipeline.md](docs/blender-unreal-pipeline.md#2-configuration)):

| Environment variable | Default | Purpose |
|---|---|---|
| `BLENDER_ASSET_LIBRARY` | `<workspace>/library` | Asset library root (manifests, packaged exports, validation, logs) |
| `BLENDER_ASSET_UNREAL_CONTENT_ROOT` | `/Game/GeneratedAssets` | Unreal destination root; must start with `/Game/` |
| `BLENDER_ASSET_DEFAULT_PROFILE` | `standard` | `prototype`, `standard`, `high` or `cinematic` |
| `BLENDER_ASSET_MAX_RETRIES` | `2` | Bounded feedback-loop retries (0..5) |
| `BLENDER_ASSET_EXPORT_TIMEOUT` | `240` | Export timeout in seconds |
| `BLENDER_ASSET_UNREAL_MCP_COMMAND` / `_ARGS` / `_TIMEOUT` | unset | Optional **existing** Unreal MCP stdio server the pipeline may request imports through |
| `BLENDER_ASSET_PIPELINE_CONFIG` | `<workspace>/pipeline_config.json` | Optional JSON config file |

The pipeline never creates, installs or replaces an Unreal MCP. Without one it
still produces an operator-ready import request JSON plus a self-contained
Unreal Python script, and reports `not_configured` / `blocked_by_gateway`
honestly.

---

## Tool categories

| Category | Tools | Examples |
|---|---|---|
| Health | 5 | `ping_blender`, `get_bridge_status`, `list_bridge_actions` |
| Scene inspection | 11 | `get_scene_info`, `get_object`, `list_objects`, `list_materials` |
| Objects | 15 | `create_primitive`, `duplicate_object`, `move_to_collection`, `set_parent` |
| Transforms | 6 | `set_transform`, `rotate_object`, `apply_transforms`, `set_origin` |
| Meshes | 8 | `create_mesh`, `join_objects`, `shade_smooth`, `mesh_cleanup` |
| Modifiers | 14 | `add_modifier`, `add_bevel`, `add_boolean`, `apply_modifier` |
| Materials | 11 | `create_material`, `assign_material`, `connect_nodes` |
| Textures | 5 | `load_image`, `create_image_texture_node` |
| UVs | 7 | `smart_uv_project`, `unwrap_selected`, `mark_seams_by_angle` |
| Cameras | 6 | `frame_objects_with_camera`, `look_at`, `set_camera_transform` |
| Lighting | 6 | `create_light`, `create_preview_lighting`, `set_world_background` |
| **Rendering** | 6 | **`render_preview`**, `render_turntable`, `read_preview_image` |
| Save / checkpoint | 9 | `create_checkpoint`, `restore_checkpoint`, `undo`, `save_blend` |
| Export | 5 | `export_glb`, `export_fbx`, `export_gltf`, `export_obj` |
| Validation | 6 | `analyze_game_asset`, `validate_game_asset`, `create_lod` |
| Advanced | 6 | `execute_blender_python`, `begin_operation`, `cancel_operation` |
| **Pipeline (Blender → Unreal)** | 9 | `pipeline_status`, `pipeline_validate_asset`, `pipeline_export_asset`, `pipeline_plan_unreal_import`, `pipeline_request_unreal_import`, `pipeline_record_import_result`, `pipeline_run_feedback_loop`, `pipeline_get_manifest`, `pipeline_list_assets` |

The 9 pipeline tools compose the existing Blender tools in-process and are
documented in [docs/blender-unreal-pipeline.md](docs/blender-unreal-pipeline.md).
For the full 135-tool reference see [docs/mcp-tools.md](docs/mcp-tools.md), and
for Unreal Game Development SDK integration see
[docs/sdk-integration-guide.md](docs/sdk-integration-guide.md).
They validate against quality profiles, export FBX (primary) or GLB/glTF with
packaged PNG/JPEG textures and a manifest, plan an Unreal import under
`/Game/GeneratedAssets/<Category>/<asset>`, request it through an existing
Unreal MCP when policy allows, verify the Unreal report, and run a bounded
correction loop (max 5 retries, safe auto-fixes only).

Conventions across every tool:

- **Rotations are DEGREES.** Blender stores radians; the bridge converts.
- **Colors are `[r, g, b]` or `[r, g, b, a]` floats in 0..1, linear.** Not
  0–255, not sRGB hex.
- Objects are addressed by name.
- Lengths are Blender units (1 unit = 1 metre by default).

See [docs/AGENT_GUIDE.md](docs/AGENT_GUIDE.md) for how an agent should drive
the toolkit.

---

## Architecture

```
MCP client (Claude Code, Claude Desktop, Cursor, ...)
     │  stdio, JSON-RPC
     ▼
blender_asset_mcp  (server/)       ← never imports bpy
  app.py      MCP server + agent instructions
  client.py   TCP protocol client
  paths.py    workspace rules
  tools/      135 typed tools (126 original + 9 pipeline_*)
  pipeline/   additive Blender → Unreal handoff (stdlib only):
              validators, export packaging, manifest, import planner,
              generated Unreal script, gateway client, bounded feedback loop
     │  TCP, newline-delimited JSON
     ▼  127.0.0.1:9876
blender_extension/  (Blender add-on "AI Bridge")
  bridge.py     listener + per-connection threads  ← never touch bpy
     │  queue.Queue
     ▼
  bpy.app.timers pump  ← Blender's MAIN THREAD
  dispatch.py → handlers/   ← the only code that calls bpy
```

The pipeline's Unreal side is optional and external: it probes an existing
Unreal MCP over stdio only when `BLENDER_ASSET_UNREAL_MCP_COMMAND` (or the
config file) points at one, and otherwise writes a request JSON + Unreal Python
script for the existing Unreal workflow. See
[docs/architecture.md](docs/architecture.md).

Two rules hold this together, and the file layout enforces them:

1. **The socket threads never call bpy.** They parse JSON and put work on a
   queue.
2. **Every bpy call happens on Blender's main thread**, run by a
   `bpy.app.timers` callback that drains that queue. The timer is registered
   with `persistent=True`, so it keeps running after a `.blend` file is loaded.

The MCP server and the Blender add-on are separate programs in separate
processes. They share nothing but the wire protocol.

### Wire protocol

One JSON object per line, in each direction.

```jsonc
// request
{"action": "create_primitive", "primitive": "cube", "name": "Crate", "_timeout": 30.0}

// success
{"ok": true, "created": "Crate", "object": { ... }, "_duration_ms": 4.2}

// failure: always structured, never silent
{"ok": false, "error": "No object named 'Crat'.", "error_type": "object_not_found",
 "action": "get_object", "suggestions": ["Crate"]}
```

`_timeout` tells Blender how long it may spend before the client gives up.
`_token` carries the access token when one is configured.

---

## Workspace

```
~/blender-asset-mcp/workspace/
  previews/      render_preview output (PNG)
  checkpoints/   timestamped .blend copies
  exports/       .glb / .gltf / .fbx / .obj
  logs/          bridge-YYYYMMDD.log (JSONL, one line per command)
  temp/          scratch saves
```

Both sides default to this folder. Change it with the **Workspace** add-on
preference in Blender and `BLENDER_MCP_WORKSPACE` for the server.
`get_bridge_status` reports both and warns if they differ. **Blender's path
takes precedence**, since Blender is the one writing the files.

Logs record the timestamp, action, duration, success and error. They store only
the size and a SHA-1 prefix of mesh arrays and Python source, never the content.

---

## Security model

| Rule | How it is enforced |
|---|---|
| Listener is localhost only | Binds to `127.0.0.1`, plus a peer-address check that drops any non-loopback connection |
| Web pages cannot drive it | Requests that start with an HTTP request line are dropped, so a browser tab POSTing to `127.0.0.1:9876` gets nothing |
| Optional access token | Set **Access token** in the add-on preferences (the ↻ button generates one and copies it to the clipboard) and `BLENDER_MCP_TOKEN` for the server. Other local programs are then refused. Compared in constant time and never logged |
| No OS commands from the bridge | The structured actions expose no shell, spawn no subprocess and open no outbound socket |
| Writes stay in the workspace | Output paths must be relative. Drive letters, `..` and reserved characters are rejected, and the resolved path is checked to be inside the workspace. Both the server and Blender check this |
| Reads are constrained | `load_image` only reads from the workspace or the open `.blend`'s folder, unless you tick **Allow reads outside workspace** |
| Checkpoints never clobber your file | `save_as_mainfile(copy=True)`, so `bpy.data.filepath` still points at your document |
| Request size is bounded | 16 MB per request |

### `execute_blender_python` is trusted local execution

This tool runs arbitrary Python in your live Blender session, with the same
power as Blender's scripting console. That includes file access and anything
else Python can do. **It is not a sandbox.** It exists so the agent can use
`bpy`/`bmesh`/`mathutils` when the structured tools don't cover a task. When
code imports modules such as `subprocess` or `socket`, the response lists them
in `notable_imports`, so their use is always visible.

Your MCP client asks for approval before tool calls, so review these calls the
way you would review any code an agent wants to run. To turn off every tool,
stop the bridge.

---

## Troubleshooting

**`bridge_unreachable` / "Cannot connect to Blender"**
Blender must be open, the AI Bridge add-on enabled, and **Start Bridge**
clicked. The sidebar panel shows Running/Stopped, the port and the last error.

**`unauthorized`**
The add-on has an access token set, and `BLENDER_MCP_TOKEN` in your MCP client
config is missing or different. After changing the token in Blender, restart
the bridge.

**"Address already in use" when starting the bridge**
Another Blender instance (or another Blender MCP add-on) still holds port
9876. Close it, or stop its bridge first.

**Tools behave the old way after updating the add-on**
Reload the add-on: untick and re-tick **AI Bridge** in Preferences, or restart
Blender.

**`timeout` on a render**
Increase samples or resolution in smaller steps. A heavy render blocks
Blender's main thread, and the bridge queue with it. Blender is still working
on the command; only the client stopped waiting.

**Preview looks washed out**
`render_preview` uses the `Standard` view transform by default, because
Blender's `AgX` desaturates colours heavily. If you passed
`view_transform="AgX"`, that is why.

**Undo does nothing**
Blender's undo stack needs a window, so in a windowless session the bridge
refuses rather than risk a crash. Use checkpoints instead; they work either
way.

**Workspace mismatch warning**
Set the add-on's **Workspace** preference and `BLENDER_MCP_WORKSPACE` to the
same folder, or clear both to use the defaults.

---

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest                       # protocol, paths, tools, pipeline, plugin; no Blender needed
python scripts/stage_antigravity_plugin.py   # stage + `agy plugin validate --strict`
python scripts/smoke_test.py           # end to end against a running bridge (needs Blender)
python scripts/install_extension.py    # copy the add-on into Blender
```

`tests/` covers the protocol client (framing, timeouts, error mapping, split
packets, tokens), the bridge's request screening, the workspace path rules and
the tool layer (request shape, validation, timeouts, description quality), plus
the pipeline and Antigravity plugin tests (fakes for Blender and Unreal; the
generated Unreal script is executed only against an in-memory fake `unreal`
module). `python -m pytest -q` currently reports **314 passed**. Real Blender
`AI Bridge` execution and live Unreal import remain unverified in this environment;
see [docs/testing-status.md](docs/testing-status.md).

## Documentation Index

- [docs/architecture.md](docs/architecture.md) — System architecture, sequence diagram, trust boundaries
- [docs/mcp-tools.md](docs/mcp-tools.md) — Full inventory of all 135 typed MCP tools
- [docs/blender-unreal-pipeline.md](docs/blender-unreal-pipeline.md) — Pipeline configuration, profiles, manifest, and Unreal handoff
- [docs/sdk-integration-guide.md](docs/sdk-integration-guide.md) — Unreal Game Development SDK / Kilo integration guide
- [docs/AGENT_GUIDE.md](docs/AGENT_GUIDE.md) — Best practices for agents driving Blender tools
- [docs/testing-status.md](docs/testing-status.md) — Authoritative separation of tested vs blocked vs unverified checks
- [docs/reference-repository-analysis.md](docs/reference-repository-analysis.md) — Upstream research & license compatibility
- [examples/](examples/) — OpenCode, Antigravity, pipeline JSON, and `.env.example` templates

Issues and pull requests are welcome.

## License

[MIT](LICENSE) © 2026 Yiğit Özdamar
