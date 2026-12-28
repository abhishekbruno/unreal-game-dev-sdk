# Unreal MCP Tool Catalog

Reference catalog of Unreal MCP tool categories exposed via the Antigravity bridge `unreal-mcp` server. Actual tool names depend on the bridge configuration; map through `references/mcp-backends.md`.

## Asset import
- asset.import_fbx / asset.import_gltf / asset.import_usd
- asset.import_settings_set (combine meshes, convert units, generate collision, LOD generation)
- asset.import_batch (directory of FBX/glTF/USD)

## Asset validation
- asset.validate (mesh, materials, collision, LODs, naming)
- asset.report (import validation report)
- asset.exists / asset.delete / asset.rename

## Content browser
- content.folder_create / content.folder_delete / content.folder_list
- content.asset_move / content.asset_copy

## Editor commands
- editor.save_all / editor.save_package
- editor.PIE_start / editor.PIE_stop
- editor.command (arbitrary Unreal Python)

## Level / actor
- actor.spawn / actor.destroy / actor.transform
- level.save / level.new

## Project
- project.settings_get / project.settings_set
- project.package / project.cook
