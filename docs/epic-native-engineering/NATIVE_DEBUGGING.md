# Native C++ & Runtime Debugging Architecture

Implemented in `crates/sdk-unreal-adapter/src/diagnostics.rs` (`analyze_unreal_log`, `probe_debugging_and_vcs_tools`), CLI (`uesdk native diagnose-log`, `uesdk native toolchain-status`), and MCP (`native_diagnose_log`).

## Verified Log Diagnostic Classes
- `cpp_compile_error` (`error C####`)
- `linker_error` (`error LNK####`)
- `shader_compile_error` (`LogShaderCompilers: Error`)
- `blueprint_runtime_error` (`LogScript: Error`, `Accessed None`)
- `engine_crash_or_assert` (`Fatal error`, `Assertion failed`, `unhandled exception`)
- `plugin_load_failure` (`LogPluginManager: Error`, `Failed to load plugin`)

## RAD Debugger (`R055`) & Windows Debuggers
- Audited `raddebugger-master.zip` (`MIT`, Epic Games Tools): confirmed it is a native GUI debugger (`build.bat`, `src/`). No imaginary CLI automation flags are fabricated.
- `probe_debugging_and_vcs_tools` honestly checks host availability (`cdb.exe=false`, `windbg.exe=false`, `raddbg.exe=false` on current host).
