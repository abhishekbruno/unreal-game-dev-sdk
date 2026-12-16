# GPU Intelligence Architecture (SDK V2.2)

## Purpose
Provide deterministic hardware inspection, plugin verification, and rendering technology compatibility resolution in Rust (`sdk-rendering`) without inferring features solely from marketing names.

## Discovery & Compatibility Rules
1. **Hardware Discovery (`uesdk gpu inspect`):**
   - Queries Windows CIM (`Win32_VideoController`, `Win32_Processor`, `Win32_ComputerSystem`), `nvidia-smi` (when NVIDIA driver present: compute capability, driver version, exact dedicated VRAM total/free), display resolution/refresh rate, and Unreal Engine plugin directories (`DLSS`, `FSR*`, `XeSS*`, `Niagara`, `PCG`, `GeometryScripting`).
2. **Feature Resolution (`uesdk gpu capabilities`):**
   - **NVIDIA DLSS Super Resolution / DLAA / Ray Reconstruction / NIS:** Requires NVIDIA RTX (`compute_cap >= 7.5` or confirmed Tensor/RT cores) **and** installed NVIDIA DLSS Unreal plugin in the engine/project.
   - **NVIDIA DLSS Frame Generation / Multi Frame Generation:** Requires RTX 40-series (Ada `compute_cap >= 8.9`) for FG and RTX 50-series (Blackwell `compute_cap >= 10.0`) for MFG — never inferred from DLSS SR support (`RTX 2050` compute cap `8.6` supports DLSS SR/DLAA, **not** FG/MFG).
   - **AMD FSR (1/2/3/4) & Intel XeSS:** Requires compatible GPU/Shader Model **and** the corresponding UE vendor plugin installed.
   - **Native Unreal Fallbacks:** Unreal `TSR`, `TAA`, `FXAA`, `DynamicResolution`, and `Native` rendering are always resolved against the active UE 5.8 engine installation.
3. **Mutual Exclusion:** Only one primary temporal/spatial upscaler (`Native`, `TAA`, `TSR`, `FXAA`, `DLSS`, `FSR`, `XeSS`) may be active at any time.
