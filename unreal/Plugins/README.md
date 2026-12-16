# Unreal Native Plugins (Preserved Compatibility)

Unreal Engine C++ plugins (`ModelContextProtocol`, `AllToolsets`, `AntigravityWorldState`, and benchmark runtime plugins such as `SDKPickupHUD` / `BlacksiteCore`) remain native UE 5.8 C++ modules. Rust does **not** replace UE-internal C++ UObjects or `ToolsetRegistry` implementations; it acts as the external control plane, orchestration engine, and guarded MCP execution gateway.
