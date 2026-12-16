# Guarded HLSL Shader Engineering (`dxc.exe`)

Implemented in `crates/sdk-rendering/src/shader.rs` and exposed via `uesdk native shader-compiler`, `uesdk native shader-validate`, and `shader_validate_hlsl` MCP tool.

## Compiler Discovery & Engine Safety

- **Discovered Compiler:** Windows Kits 10 `dxc.exe` (`dxcompiler.dll: 1.8 - 1.8.2502.11; dxil.dll: 1.8`).
- **Engine Preservation:** Reads `D:\UE_5.8\Engine\Binaries\ThirdParty\ShaderConductor\Win64\dxcompiler.dll` presence read-only; never replaces or edits Engine shader binaries or `.usf` files. Compiles into an isolated `tempfile::tempdir()` with a `10,000 ms` execution timeout.

## All 7 Mandatory Live Shader Validation Cases (`cargo test -p sdk-rendering`)

1. Valid Vertex Shader (`vs_6_0`): **Passed** (`DXIL` binary > 0 B)
2. Valid Pixel Shader (`ps_6_0`): **Passed** (`DXIL` binary > 0 B)
3. Valid Compute Shader (`cs_6_0`): **Passed** (`2,956` B DXIL, SHA-256 `2b6f47456fc217a9e369265ca9c6e46803acb9dc09792992efb0db726630ecce`)
4. Intentionally Invalid HLSL Syntax: **Caught structured `error:` diagnostic (`valid=false`)**
5. Unsupported Shader Profile (`cs_9_9`): **Rejected cleanly (`valid=false`)**
6. Invalid Entry Point (`NonExistentEntry`): **Rejected cleanly (`valid=false`)**
7. Missing `#include` Dependency: **Rejected cleanly (`valid=false`)**

## SPIR-V Honest Capability Probe

Probing Windows Kits 10 `dxc.exe` with `--spirv` returned: `dxc failed : SPIR-V CodeGen not available. Please recompile with -DENABLE_SPIRV_CODEGEN=ON.` SPIR-V emission is therefore honestly marked unavailable on stock Windows Kits `dxc.exe`.
