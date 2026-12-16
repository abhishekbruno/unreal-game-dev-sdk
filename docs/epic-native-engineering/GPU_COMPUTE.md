# GPU Compute & Rendering Intelligence

## Compute Shader Validation

- `ue-compute-shaders` (`cs_6_0`) validates compute shader syntax, threadgroup attributes (`[numthreads(x,y,z)]`), and `RWStructuredBuffer` UAV bindings via isolated `dxc.exe` execution beforeUnreal RDG integration.
- `ue-render-dependency-graph` guides UE `5.8.4` `FRDGBuilder` pass setup and transient resource lifetimes without requiring Unreal Engine EULA header publication.

## Hardware Target Constraints (RTX 2050 `4096 MB` VRAM)

- Standalone DXC compiles CPU-side in ~`0.2s`–`1.5s`.
- Live GPU compute dispatch timing requires interactive Unreal Insights / RenderDoc GPU timestamps and is never fabricated from offline DXIL compilation.
