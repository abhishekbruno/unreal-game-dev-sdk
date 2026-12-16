# Remaining Gaps & Honest Limitations

1. **SPIR-V Shader Emission:** Windows Kits 10 `dxc.exe` (`1.8.2502.11`) reported `SPIR-V CodeGen not available`; SPIR-V compilation remains unavailable unless a SPIR-V-enabled DXC build (`-DENABLE_SPIRV_CODEGEN=ON`) is installed.
2. **Host Video Motion Capture (`CE-R02`):** `opencv-python` (`cv2`) and `mediapipe` are absent from host Python `3.12.10`; `character-video-mocap-preflight` remains honestly `BLOCKED`.
3. **Optional External Tools Not Installed:** `lore.exe`, `cdb.exe`, `windbg.exe`, `raddbg.exe`, Autodesk Maya (`EPIC-R04`), and Autodesk MotionBuilder (`EPIC-R05`) are absent on this host and kept optional/conditional.
4. **Windowed PIE Gameplay / FPS & GPU Compute RenderDoc Timestamps:** Headless commandlet runs verify persistence and zero-error startup but do not execute an interactive windowed viewport for live GPU FPS telemetry or Niagara fluid simulation benchmarks.
5. **Dual-Hash Archive Snapshots:** `R007`/`R008` and `R009`/`R010` are byte-identical duplicate pairs (55 unique repositories/snapshots out of 57 ZIPs).
