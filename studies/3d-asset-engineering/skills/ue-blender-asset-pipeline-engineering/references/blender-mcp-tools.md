# Blender MCP Tool Catalog

Reference catalog of Blender MCP tool categories. Actual tool names depend on the registered Blender MCP backend; map through `references/mcp-backends.md`.

## Scene authoring
- object.create (mesh, empty, armature, camera, light)
- object.transform (location, rotation, scale)
- object.apply_transforms
- object.select / object.deselect / object.set_active
- object.join / object.separate
- object.parent / object.unparent

## Mesh editing
- mesh.vertices_add / mesh.vertices_remove
- mesh.faces_add / mesh.faces_remove
- mesh.extrude / mesh.inset / mesh.bevel
- mesh.loop_cut / mesh.knife
- mesh.merge / mesh.remove_doubles
- mesh.normals_recalculate / mesh.normals_flip
- mesh.shade_flat / mesh.shade_smooth
- mesh.subdivide / mesh.decimate
- mesh.modifier_add / mesh.modifier_apply / mesh.modifier_remove

## UV & materials
- uv.unwrap / uv.smart_project / uv.cube_project
- uv.pack_islands
- material.create / material.assign / material.slot_add / material.slot_remove
- material.node_add / material.node_link / material.node_set
- texture.load / texture.bake

## Armature & animation
- armature.create / armature.bone_add / armature.bone_remove
- armature.weight_paint / armature.weight_normalize
- animation.action_create / animation.action_bake
- animation.nla_add / animation.nla_bake

## Export
- export.fbx / export.gltf / export.glb / export.usd / export.obj / export.stl
- export.settings_set (axis_up, axis_forward, apply_scale, embed_textures, bake_anim)

## Validation
- scene.stats (verts, faces, objects, materials)
- mesh.validate (manifold, normals, UVs, polycount)
- collision.validate (UCX/UBX/USP/UCP naming, convexity, volume)
- lod.validate (screen sizes, count, deviation)
