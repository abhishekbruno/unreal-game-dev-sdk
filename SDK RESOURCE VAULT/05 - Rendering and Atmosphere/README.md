# 05 — Rendering, Atmosphere & Adaptive GPU Optimization

- **Rust Runtimes**: [`crates/sdk-rendering/src/lib.rs`](../../crates/sdk-rendering/src/lib.rs), [`crates/sdk-visual/src/lib.rs`](../../crates/sdk-visual/src/lib.rs), [`crates/sdk-visual/src/quality_gate.rs`](../../crates/sdk-visual/src/quality_gate.rs)
- **13-Dimension Expert Visual Quality Gate**: `uesdk visual expert-gate` / `sdk_mcp::evaluate_expert_visual_gate` ([`evidence/Runtime/expert_quality_gate_v24.json`](../../evidence/Runtime/expert_quality_gate_v24.json))
- **Visual Studio MIT Pack (`UnrealEngine5-Skills`)**: [`licenses/UnrealEngine5-Skills.MIT.txt`](../../licenses/UnrealEngine5-Skills.MIT.txt) — Physical lighting, Lumen, AO, Contact Shadows, Atmospheric Scattering, Volumetric Fog & Clouds, Local Fog Volumes, Dynamic Weather, Day/Night Simulation, DLSS/DLAA/FSR/XeSS/TSR
- **Production Studio Optimization & UI**: `ue-gpu-intelligence`, `ue-adaptive-rendering`, `ue-frame-generation`, `ue-vram-optimization`, `ue-graphics-settings-ui`, `ue-visual-critique`, `ue-visual-certification`
- **Measured 1080p Telemetry (`RTX 2050`)**: [`evidence/Performance/upscaling_benchmark_v23.json`](../../evidence/Performance/upscaling_benchmark_v23.json), [`evidence/Assets/gpu_inspect_v23.json`](../../evidence/Assets/gpu_inspect_v23.json)
