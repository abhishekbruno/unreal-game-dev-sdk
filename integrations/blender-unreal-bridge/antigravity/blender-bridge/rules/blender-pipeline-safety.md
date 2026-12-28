---
trigger: model_decision
description: Apply Blender and Unreal asset handoff safety rules whenever using the Blender Asset Bridge plugin (blender MCP server, pipeline_* tools, or Unreal import requests).
---

# Blender -> Unreal Asset Pipeline Safety Rules

These rules apply to every Blender asset creation, validation, export and Unreal handoff request.

1. **Evidence before claims.** Never say an asset was built, validated, exported, imported or
   verified unless the corresponding MCP tool call returned that result. `blocked`,
   `awaiting_verification`, `not_configured`, `blocked_by_gateway`, `needs_corrections` and
   `retries_exhausted` are not successes; report them as they are.
2. **Use the existing servers only.** Blender is reached through the `blender` MCP server of
   this plugin. Unreal is reached only through the pre-existing Unreal MCP. Never add a second
   Blender or Unreal MCP server, never bypass or disable the Unreal gateway policy, and never
   send requests straight to an Unreal HTTP endpoint to get around a denied import tool.
3. **No silent installs or launches.** Do not install Blender, Unreal Engine or add-ons, and do
   not start/restart editors or kill processes to make a check pass. If Blender is unreachable,
   tell the user how to open Blender with the AI Bridge extension and start the bridge.
4. **Stay inside the pipeline library.** Pipeline outputs belong under the configured library
   root (`Assets/<Category>/<asset_name>/...`, `Logs/pipeline.jsonl`). Never write outside it,
   never edit assets outside the destination folder of the asset being imported, and never
   delete or overwrite unrelated project files, `.blend` files or Unreal content.
5. **Validate before exporting, export before importing.** Do not export when Blender-side
   validation failed, and do not plan or request a Unreal import while validation overall is
   not `passed` or `warning`. Fix blocking issues or surface the correction requests.
6. **Explicit scope and explicit opt-ins.** Pass `objects=[...]` for multi-object scenes rather
   than relying on selection. Nanite is opt-in only (`nanite=true`) for eligible static meshes;
   never enable it automatically. `parent_materials` may only reference existing `/Game/...`
   assets. `force_reimport=true` and `allow_overwrite=false` are deliberate operator choices.
7. **Bounded loops only.** The feedback loop is capped at 5 retries (config and tool schema
   enforce 0..5). Never wrap `pipeline_run_feedback_loop`, export or import calls in an
   unbounded agent loop. When the loop returns `needs_corrections`, `awaiting_verification`,
   `blocked` or `retries_exhausted`, stop and report the correction requests and `next_step`.
8. **No fake fallbacks.** Never write a report, manifest, fingerprint or validation result by
   hand to make the pipeline look complete. Verification reports must come from the generated
   Unreal script or the operator who ran it.
9. **Secrets and tokens.** Do not echo bridge tokens, environment dumps or credentials in
   replies, manifests or logs. `pipeline_status` and manifests contain no tokens; keep it that
   way when reporting configuration.
