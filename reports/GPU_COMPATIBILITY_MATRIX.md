# GPU Compatibility Matrix (SDK V2.2)

**Hardware Inspection Source:** `uesdk.exe gpu inspect --engine D:\UE_5.8` ([Evidence/Performance/gpu_inspect.json](../Evidence/Performance/gpu_inspect.json))  
**Compatibility Resolver Source:** `uesdk.exe rendering compatibility --engine D:\UE_5.8` ([Evidence/Rendering/rendering_compatibility.json](../Evidence/Rendering/rendering_compatibility.json))

## 1. Detected Host Hardware & UE 5.8 Environment

- **Primary Discrete GPU:** `NVIDIA GeForce RTX 2050` (Ampere architecture, CUDA compute capability `8.6`, `4096 MB` dedicated VRAM, `3906 MB` free at snapshot time, driver `32.0.16.2147 (NVIDIA 621.47)`, DX12, Vulkan, SM6, connected panel `2560x1440 @ 119 Hz`)
- **Integrated Adapter:** `Intel(R) UHD Graphics` (`2047 MB`, SM6, `1920x1080 @ 144 Hz`)
- **Host CPU & Memory:** `11th Gen Intel(R) Core(TM) i5-11400H @ 2.70GHz` (`6` cores / `12` threads), `16,105 MB` RAM
- **Unreal Engine:** `5.8.4` (`D:\UE_5.8`)
- **Installed Relevant UE Plugins:** `Reflex.uplugin` (`true`), `Niagara` (`true`), `PCG` (`true`), `GeometryScripting` (`true`), `ModelingToolsEditorMode` (`true`)
- **Absent Third-Party Upscaler Plugins:** `DLSS` (`false`), `DLSS Frame Generation` (`false`), `FSR` (`false`), `XeSS` (`false`)

## 2. Feature Compatibility Matrix

| Technology | Hardware Supported | UE Plugin Installed | Usable on Host | Classification & Constraint Reason |
|---|---:|---:|---:|---|
| **Unreal TSR** | Yes | Yes (Built-in) | **Yes** | Recommended primary DX12 SM6 temporal upscaler (`recommended_primary_upscaler: "tsr"`) |
| **Unreal TAA / FXAA / Native** | Yes | Yes (Built-in) | **Yes** | Verified native anti-aliasing and 100% scale baselines |
| **NVIDIA Reflex Low Latency** | Yes | Yes (`Reflex.uplugin`) | **Yes** | Hardware & UE 5.8 plugin verified present |
| **NVIDIA DLSS SR & DLAA** | Yes | No | **No** | Ampere Tensor cores support DLSS SR/DLAA (note: DLAA improves AA quality, not FPS), but official NVIDIA DLSS UE plugin is not installed |
| **NVIDIA DLSS Frame Generation** | **No** | No | **No** | Blocked cleanly: RTX 2050 Ampere (`8.6`) lacks Optical Flow Accelerator required by Ada Lovelace (`>= 8.9`) |
| **NVIDIA DLSS Multi Frame Generation** | **No** | No | **No** | Blocked cleanly: requires RTX 50-series Blackwell (`>= 10.0`) |
| **AMD FSR (Spatial / Temporal / FG)** | Yes (SM6) | No | **No** | Cross-vendor SM6 hardware capable, but AMD FSR UE plugin is absent |
| **Intel XeSS** | Yes (SM6) | No | **No** | SM6 hardware capable, but Intel XeSS UE plugin is absent |
| **Lumen Hardware Ray Tracing** | No (VRAM floor) | Yes (Built-in) | **No** | Blocked by `< 6144 MB` VRAM policy (`4096 MB` dedicated VRAM -> enforce Lumen Software Ray Tracing) |
