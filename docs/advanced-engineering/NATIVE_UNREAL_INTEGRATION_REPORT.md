# Native Unreal integration report

The runtime exchange tool validates protocol version, project binding, Unreal world ID, editor/PIE/standalone instance, generation and capture identity. Cancellation, world closure, a mismatched base hash or a stale world context blocks the staging request. It produces a checkpoint candidate for game-thread application after a fresh identity and approval check. It does not pass Unreal pointers or start an editor.

A separate disposable UE 5.8.4 Python commandlet provided real editor evidence. The Rust MCP CPU compute fixture returned a sample which mapped to x=1136 cm. The editor created an actor and read back x=1136.0 cm and z=100.0 cm. The process exited 0. No existing project was opened.

Run `cargo build -p sdk-cli`, then `python scripts/verify_advanced_editor.py --engine D:/UE_5.8`. The harness creates a fresh project under the local evidence vault. The first receipt is in `.local/advanced-engineering-evidence/ue-fixture-aa5b1f94/sdk-receipt.json` and the matching editor marker appears in that folder's `unreal.log`. This is editor commandlet evidence. PIE/standalone simulation, asset application, world reload, runtime cancellation and runtime bridge transport remain unverified.
