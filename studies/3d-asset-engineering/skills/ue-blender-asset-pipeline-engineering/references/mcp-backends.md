# MCP Backends

Two MCP backends participate in the Blender-to-Unreal pipeline:

| Backend | Role | Config location | Status |
|---------|------|-----------------|--------|
| Blender MCP | Blender scene authoring, validation, export | `C:\Users\zone\.gemini\config\mcp_config.json` | NOT REGISTERED |
| Unreal MCP | Unreal import, asset validation, editor commands | bridge `mcp_config.json` | REGISTERED (`unreal-mcp`) |

## Blender MCP registration

No Blender MCP server is registered in the global MCP config. Before live Blender operations, register one of the MIT-licensed reference backends:

- `mrwan84/blender-mcp-server` — ~80 tools / 16 categories; Node.js + Python WebSocket RPC bridge
- `kleer001/blender-mcp` — 175 tools / 25 domains; Blender 4.2 LTS
- `soozs1/Blender-MCP` — security-focused fork (token auth, telemetry removed)

Example global MCP config entry (adapt paths/ports to your installation):

```json
{
  "mcpServers": {
    "blender-mcp": {
      "command": "node",
      "args": ["C:/path/to/blender-mcp-server/dist/index.js"],
      "env": { "BLENDER_HOST": "127.0.0.1", "BLENDER_PORT": "9876" }
    }
  }
}
```

## Unreal MCP

The `unreal-mcp` server is registered in the Antigravity bridge MCP config at
`C:\Users\zone\.gemini\config\plugins\unreal-antigravity-bridge\mcp_config.json`.
It exposes Unreal editor commands (import, validate, save, PIE) over the bridge endpoint.
The bridge endpoint is not reachable in this headless environment.

## Tool mapping

Tool names in scripts/recipes are client/legacy examples. Map them through `references/blender-mcp-tools.md` and `references/unreal-mcp-tools.md`, then through your agent-host MCP guide. Preserve the selected backend for the whole task.

## Security

Prefer the `soozs1/Blender-MCP` security-focused variant (token auth, telemetry removed) when the Blender MCP server is exposed beyond localhost.
