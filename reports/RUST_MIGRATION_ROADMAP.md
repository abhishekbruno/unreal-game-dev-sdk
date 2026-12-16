# Rust Migration Roadmap

1. **SDK V1 Baseline (`sdk-v1-baseline` tag on `main`)** — Verified 24 V1 unit tests passing, 7 Antigravity V1 plugin packages passing strict validation, and Sentinel Arena PIE evidence preserved intact.
2. **Cargo Workspace & Core Domain (`sdk-core`, `sdk-security`, `sdk-capabilities`, `sdk-assets`, `sdk-telemetry`)** — Implemented shared models, loopback & process identity guards, V2 registry loader, atomic writes, and telemetry.
3. **Bridge & Adapter Parity (`sdk-unreal-adapter`, `sdk-orchestrator`)** — Implemented loopback-only JSON-RPC/SSE client, PowerShell CIM listener verification, serialized editor mutation mutex, cancellation, and checkpoints.
4. **Official MCP Server & CLI (`sdk-mcp`, `sdk-cli`)** — Built `rmcp` v3.15.0 stdio server (`uesdk mcp-serve`) and unified `uesdk.exe` release binary.
5. **Antigravity-Native Studio & Skill Integration** — Converted 31 MIT-licensed UE 5.8 skills (`quodsoler`), quarantined unlicensed/Claude-specific archives, authored `ue-sdk-quality-certification` and `unreal-game-development-sdk`, and installed global discovery.
6. **Parity, Benchmarks & Independent Project Blacksite Certification** — Compare Python V1 vs Rust V2 workloads and certify `benchmarks/blacksite/` across all seven studios.
7. **Default Runtime Cutover** — Keep Python V1 `sdk.py` / `install.py` / `doctor.py` functional until parity, regression, and Project Blacksite checks are fully signed off.
