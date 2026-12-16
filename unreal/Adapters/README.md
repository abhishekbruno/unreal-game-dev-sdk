# Unreal Bridge Adapters

`sdk-unreal-adapter` communicates with Unreal Engine 5.8.4 through:
1. Loopback-only Streamable HTTP / SSE JSON-RPC 2.0 (`http://127.0.0.1:<port>/mcp`) with strict `NoRedirect`, `no_proxy`, and Windows two-factor `UnrealEditor.exe` + `.uproject` identity verification.
2. Installed `unreal-antigravity-bridge` CLI and `inspection_gateway.py` for operator-reviewed scene/Blueprint/PIE workflows.
