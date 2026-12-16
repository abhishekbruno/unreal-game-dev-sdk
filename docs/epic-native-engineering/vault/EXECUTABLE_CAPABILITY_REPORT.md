# Executable Capability Report

## Rust CLI & MCP Capabilities Verified Live
- `uesdk native discover-engine` / `native_discover_engine`: Scanned `D:\UE_5.8` (`5.8.4`, `722` `Build.cs` / `894` `.uplugin`).
- `uesdk native metahuman-stack` / `native_metahuman_stack`: Audited all 12 MetaHuman/Chaos/Animation plugins + MLDeformer compatibility.
- `uesdk native shader-validate` / `shader_validate_hlsl`: Executed Windows SDK `dxc.exe` `1.8.2502.11` across all 7 HLSL test cases (`vs_6_0`, `ps_6_0`, `cs_6_0`, syntax error, unsupported profile, bad entry, missing include).
- `uesdk native diagnose-log` / `native_diagnose_log`: Parsed UBT compile, linker, shader, Blueprint runtime, and assertion diagnostics + scanned `1,724` live UE 5.8.4 log lines cleanly (`0` errors).
- `uesdk native toolchain-status` & `uesdk native route`: Verified Git/debugger probing and installed-only dynamic routing.
- `blender_tools_adapter.py` + `blender_character_rig.py` + UE `5.8.4` headless Commandlet (`EpicNativeEngineeringLab`): Verified FBX `7400` overwrite refusal guard, UE import, save, and independent process reopen persistence.
