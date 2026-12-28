# MCP Tool Reference

Complete inventory of all **135** MCP tools exposed by `Blender Asset MCP` (126 Blender tools + 9 `pipeline_*` handoff tools).

All tools use:
- **Rotations in DEGREES** (converted to radians by the Blender bridge).
- **Linear RGB/RGBA floats in `0..1`** for colors.
- **Object names** as unique identifiers.
- **Workspace-confined relative paths** for file outputs.

## Summary by Category

| Category | Module | Count |
|---|---|---:|
| [Health](#health) | `tools/health.py` | 5 |
| [Scene Inspection](#scene-inspection) | `tools/scene.py` | 11 |
| [Objects](#objects) | `tools/objects.py` | 15 |
| [Transforms](#transforms) | `tools/transforms.py` | 6 |
| [Meshes](#meshes) | `tools/meshes.py` | 8 |
| [Modifiers](#modifiers) | `tools/modifiers.py` | 14 |
| [Materials](#materials) | `tools/materials.py` | 11 |
| [Textures](#textures) | `tools/textures.py` | 5 |
| [UVs](#uvs) | `tools/uv.py` | 7 |
| [Cameras](#cameras) | `tools/camera.py` | 6 |
| [Lighting](#lighting) | `tools/lighting.py` | 6 |
| [Rendering](#rendering) | `tools/render.py` | 6 |
| [Save & Checkpoints](#save-checkpoints) | `tools/files.py` | 9 |
| [Export](#export) | `tools/export.py` | 5 |
| [Validation, Collision & LODs](#validation-collision-lods) | `tools/validation.py` | 6 |
| [Advanced & Operations](#advanced-operations) | `tools/advanced.py` | 6 |
| [Blender → Unreal Pipeline](#blender-unreal-pipeline) | `tools/pipeline.py` | 9 |
| **Total** | | **135** |

## Health

Module: `server/blender_asset_mcp/tools/health.py` (5 tools)

### `ping()`

Check that this MCP server process is alive. Does not contact Blender.

### `ping_blender()`

Check that Blender is running with the AI Bridge started.

### `get_blender_version()`

Blender version, build and Python version of the running instance.

### `get_bridge_status()`

Bridge health: version, host/port, scene name, open .blend path, workspace directories, command counters and the last error.

### `list_bridge_actions()`

List every action the Blender bridge accepts.

## Scene Inspection

Module: `server/blender_asset_mcp/tools/scene.py` (11 tools)

### `get_scene_info()`

Overview of the current Blender scene: every object with its type and location, counts by type, total vertices/triangles, active camera, selection, collections, materials, render settings and world bounds.

### `list_objects(type=…, name_contains=…, collection=…)`

List scene objects with name, type, location, size and visibility.

| Parameter | Required | Description |
|---|---|---|
| `type` | no | `any` |
| `name_contains` | no | Case-insensitive substring filter |
| `collection` | no | Limit to one collection |

### `get_object(name, include_mesh_stats=…)`

Everything about one object: transform (rotation in degrees), dimensions, visibility, collections, parent and children, material slots, world bounds, and for meshes the geometry statistics, UV layers and modifier stack.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Exact object name |
| `include_mesh_stats` | no | Include vertex/edge/face/triangle counts, UV layers, materials and modifiers for mesh objects |

### `get_selected_objects()`

The current selection and the active object.

### `get_active_object()`

The active object in full detail, or null when nothing is active.

### `list_collections()`

Collection tree with object membership and visibility flags.

### `list_materials()`

Every material in the blend file with its users and blend settings.

### `list_cameras()`

Every camera with transform, lens, field of view and clipping range.

### `list_lights()`

Every light with type, energy, colour and type-specific settings.

### `list_images()`

Every image datablock: path, resolution, colour space and usage.

### `get_mesh_data(name, limit=…)`

Raw vertex/edge/face arrays for a mesh.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Mesh object name |
| `limit` | no | Refuse if the mesh has more vertices than this |

## Objects

Module: `server/blender_asset_mcp/tools/objects.py` (15 tools)

### `create_primitive(primitive, name=…, location=…, rotation=…, scale=…, collection=…, radius=…, size=…, depth=…, vertices=…, segments=…, ring_count=…, subdivisions=…, shade_smooth=…)`

Add a primitive mesh object to the scene.

| Parameter | Required | Description |
|---|---|---|
| `primitive` | yes | Which primitive to add (allowed: `cube`, `sphere`, `uv_sphere`, `ico_sphere`, `cylinder`, `cone`, `plane`, `torus`, `circle`, `grid`, `monkey`) |
| `name` | no | Name for the new object |
| `location` | no | [x, y, z] in Blender units |
| `rotation` | no | [x, y, z] euler rotation in DEGREES |
| `scale` | no | [x, y, z] in Blender units |
| `collection` | no | Collection to put it in; created if missing |
| `radius` | no | `any` |
| `size` | no | Edge length for cube/plane/grid |
| `depth` | no | Height for cylinder/cone |
| `vertices` | no | Radial segments for cylinder/cone/circle |
| `segments` | no | UV sphere longitude segments |
| `ring_count` | no | UV sphere latitude rings |
| `subdivisions` | no | Ico sphere subdivisions |
| `shade_smooth` | no | `boolean` |

### `create_cube(name=…, x=…, y=…, z=…, size=…)`

Create a cube at (x, y, z).

| Parameter | Required | Description |
|---|---|---|
| `name` | no | `string` |
| `x` | no | `number` |
| `y` | no | `number` |
| `z` | no | `number` |
| `size` | no | `any` |

### `create_empty(name=…, location=…, rotation=…, display_type=…, display_size=…, collection=…)`

Create an Empty. Useful as a parent, a pivot, or the offset target of an Array modifier.

| Parameter | Required | Description |
|---|---|---|
| `name` | no | `string` |
| `location` | no | [x, y, z] in Blender units |
| `rotation` | no | [x, y, z] euler rotation in DEGREES |
| `display_type` | no | (allowed: `PLAIN_AXES`, `ARROWS`, `SINGLE_ARROW`, `CUBE`, `SPHERE`, `CONE`, `IMAGE`) |
| `display_size` | no | `number` |
| `collection` | no | `any` |

### `delete_object(name, delete_children=…)`

Delete one object. DESTRUCTIVE -- make a checkpoint first if it matters.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Object to delete |
| `delete_children` | no | `boolean` |

### `delete_objects(names, delete_children=…)`

Delete several objects. DESTRUCTIVE -- make a checkpoint first.

| Parameter | Required | Description |
|---|---|---|
| `names` | yes | Objects to delete |
| `delete_children` | no | `boolean` |

### `duplicate_object(name, new_name=…, location=…, offset=…, rotation=…, scale=…, linked=…, collection=…)`

Duplicate an object, optionally moving the copy.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Object to copy |
| `new_name` | no | `any` |
| `location` | no | [x, y, z] in Blender units |
| `offset` | no | [x, y, z] added to the source location |
| `rotation` | no | [x, y, z] euler rotation in DEGREES |
| `scale` | no | [x, y, z] in Blender units |
| `linked` | no | Share mesh data with the original (edits affect both) |
| `collection` | no | `any` |

### `rename_object(name, new_name, rename_data=…)`

Rename an object. Blender appends .001 if the name is taken.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `new_name` | yes | `string` |
| `rename_data` | no | Rename the mesh datablock too |

### `set_active_object(name, select=…)`

Make an object active. Many operators act on the active object.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `select` | no | `boolean` |

### `select_objects(names, extend=…, active=…)`

Set the selection. Tools that default to "the selection" use this.

| Parameter | Required | Description |
|---|---|---|
| `names` | yes | Objects to select |
| `extend` | no | Add to the selection instead of replacing it |
| `active` | no | Which of them becomes active |

### `deselect_all()`

Clear the selection.

### `hide_object(name, viewport=…, render=…)`

Hide an object. Hidden objects are skipped by render_preview's auto framing.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `viewport` | no | Hide in the viewport |
| `render` | no | Hide in renders too |

### `show_object(name, render=…)`

Unhide an object in the viewport and (by default) in renders.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `render` | no | `boolean` |

### `move_to_collection(names, collection, create=…)`

Move objects into a collection, unlinking them from their current ones.

| Parameter | Required | Description |
|---|---|---|
| `names` | yes | `array` |
| `collection` | yes | Target collection name |
| `create` | no | Create the collection if missing |

### `create_collection(name, parent=…)`

Create a collection, optionally nested inside another.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `parent` | no | `any` |

### `set_parent(child, parent=…, keep_transform=…)`

Parent one object to another (or clear its parent).

| Parameter | Required | Description |
|---|---|---|
| `child` | yes | `string` |
| `parent` | no | Parent object name; omit to unparent |
| `keep_transform` | no | Preserve the child's world transform |

## Transforms

Module: `server/blender_asset_mcp/tools/transforms.py` (6 tools)

### `set_transform(name, location=…, rotation=…, scale=…)`

Set an object's ABSOLUTE location, rotation (degrees) and/or scale.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Object to transform |
| `location` | no | [x, y, z] in Blender units |
| `rotation` | no | [x, y, z] euler rotation in DEGREES |
| `scale` | no | [x, y, z] in Blender units |

### `translate_object(name, translation, local=…)`

Move an object by a delta (relative).

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `translation` | yes | [x, y, z] in Blender units |
| `local` | no | Move along the object's own axes instead of world axes |

### `rotate_object(name, rotation)`

Rotate an object by a delta in degrees (relative).

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `rotation` | yes | [x, y, z] delta in DEGREES, added to the current rotation |

### `scale_object(name, scale, absolute=…)`

Scale an object. By default `scale` multiplies the current scale.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `scale` | yes | [x, y, z] in Blender units |
| `absolute` | no | Set the scale outright instead of multiplying the current one |

### `apply_transforms(names=…, location=…, rotation=…, scale=…, force_multi_user=…)`

Bake rotation and scale into the mesh data.

| Parameter | Required | Description |
|---|---|---|
| `names` | no | Object names. Omit to use the current selection. |
| `location` | no | Bake location too (moves the origin to the world origin) |
| `rotation` | no | `boolean` |
| `scale` | no | `boolean` |
| `force_multi_user` | no | Make shared mesh data single-user first instead of refusing |

### `set_origin(name, mode=…)`

Move an object's origin without moving its geometry.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `mode` | no | BASE puts the origin at the centre of the footprint on the lowest Z -- the usual choice for props that stand on the ground (allowed: `ORIGIN_GEOMETRY`, `ORIGIN_CENTER_OF_MASS`, `ORIGIN_CENTER_OF_VOLUME`, `ORIGIN_CURSOR`, `BASE`) |

## Meshes

Module: `server/blender_asset_mcp/tools/meshes.py` (8 tools)

### `create_mesh(name, vertices, faces=…, edges=…, location=…, rotation=…, scale=…, collection=…, shade_smooth=…, recalculate_normals=…)`

Build a mesh from explicit geometry.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Name for the new object |
| `vertices` | yes | [[x, y, z], ...] in local space |
| `faces` | no | [[i, j, k, ...], ...] indices into vertices, counter-clockwise seen from outside |
| `edges` | no | [[i, j], ...] for standalone edges; faces create their own edges |
| `location` | no | [x, y, z] in Blender units |
| `rotation` | no | [x, y, z] euler rotation in DEGREES |
| `scale` | no | [x, y, z] in Blender units |
| `collection` | no | `any` |
| `shade_smooth` | no | `boolean` |
| `recalculate_normals` | no | Make face normals consistent afterwards |

### `join_objects(names, target=…)`

Join mesh objects into one. The others are consumed. DESTRUCTIVE.

| Parameter | Required | Description |
|---|---|---|
| `names` | yes | Mesh objects to merge |
| `target` | no | Which one survives; defaults to the first |

### `separate_object(name, mode=…)`

Split one mesh object into several.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `mode` | no | LOOSE splits disconnected shells; MATERIAL splits by material slot (allowed: `LOOSE`, `MATERIAL`) |

### `recalculate_normals(names=…, inside=…)`

Make face normals consistent and outward-facing.

| Parameter | Required | Description |
|---|---|---|
| `names` | no | Object names. Omit to use the current selection. |
| `inside` | no | Point normals inward instead |

### `shade_smooth(names=…, auto_smooth_angle=…)`

Switch objects to smooth shading, optionally with an auto-smooth angle.

| Parameter | Required | Description |
|---|---|---|
| `names` | no | Object names. Omit to use the current selection. |
| `auto_smooth_angle` | no | Degrees. Adds Blender's Smooth by Angle modifier so edges sharper than this stay faceted -- 30 is a good default for hard-surface props |

### `shade_flat(names=…)`

Switch objects to flat (faceted) shading.

| Parameter | Required | Description |
|---|---|---|
| `names` | no | Object names. Omit to use the current selection. |

### `mesh_cleanup(name, merge_by_distance=…, merge_distance=…, delete_loose=…)`

Conservative mesh hygiene: merge coincident vertices and drop loose geometry. Modifies the mesh -- checkpoint first.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `merge_by_distance` | no | `boolean` |
| `merge_distance` | no | `number` |
| `delete_loose` | no | Remove vertices and edges not attached to any face |

### `triangulate_mesh(name)`

Convert every face to triangles, permanently.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |

## Modifiers

Module: `server/blender_asset_mcp/tools/modifiers.py` (14 tools)

### `add_modifier(name, type, modifier_name=…, settings=…, use_defaults=…)`

Add and configure a modifier in one call.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Object to add the modifier to |
| `type` | yes | Modifier type (allowed: `BEVEL`, `SUBSURF`, `MIRROR`, `SOLIDIFY`, `ARRAY`, `BOOLEAN`, `DECIMATE`, `WEIGHTED_NORMAL`, `TRIANGULATE`, `WELD`, `EDGE_SPLIT`, `REMESH`, `SHRINKWRAP`, `DISPLACE`, `SCREW`, `SKIN`, `SMOOTH`, `CAST`, `WIREFRAME`, `SIMPLE_DEFORM`, `MASK`, `BUILD`, `MULTIRES`, `UV_PROJECT`, `NORMAL_EDIT`, `DATA_TRANSFER`, `NODES`, `CURVE`, `LATTICE`, `HOOK`, `ARMATURE`) |
| `modifier_name` | no | Name for this modifier instance |
| `settings` | no | Blender property names, e.g. {"width": 0.02, "segments": 3}. Angles are DEGREES. Properties that point at another object (boolean 'object', array 'offset_object', mirror 'mirror_object') take that object's NAME. |
| `use_defaults` | no | Apply the bridge's game-friendly defaults for this type before your settings |

### `set_modifier(name, modifier, settings)`

Change settings on an existing modifier. Angles are DEGREES.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `modifier` | yes | `string` |
| `settings` | yes | `object` |

### `remove_modifier(name, modifier)`

Remove a modifier without applying it.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `modifier` | yes | `string` |

### `apply_modifier(name, modifier, force_multi_user=…)`

Bake a modifier into the mesh. IRREVERSIBLE without undo or a checkpoint.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `modifier` | yes | `string` |
| `force_multi_user` | no | Make shared mesh data single-user first |

### `apply_all_modifiers(name, force_multi_user=…)`

Bake the whole modifier stack, in order. IRREVERSIBLE -- checkpoint first.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `force_multi_user` | no | `boolean` |

### `list_modifiers(name)`

The object's modifier stack with each modifier's key settings.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |

### `add_bevel(name, width=…, segments=…, angle_limit=…, limit_method=…, harden_normals=…, profile=…, modifier_name=…)`

Add a Bevel modifier -- the cheapest way to make hard edges catch light.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `width` | no | Bevel width in units |
| `segments` | no | `integer` |
| `angle_limit` | no | Only bevel edges sharper than this (degrees) |
| `limit_method` | no | (allowed: `NONE`, `ANGLE`, `WEIGHT`, `VGROUP`) |
| `harden_normals` | no | Keep the shading of the original faces; needs smooth shading and a Weighted Normal modifier after it |
| `profile` | no | `number` |
| `modifier_name` | no | `any` |

### `add_subdivision(name, levels=…, render_levels=…, subdivision_type=…, modifier_name=…)`

Add a Subdivision Surface modifier. Each level multiplies faces by ~4 -- keep levels low for game assets.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `levels` | no | Viewport subdivision level |
| `render_levels` | no | `integer` |
| `subdivision_type` | no | (allowed: `CATMULL_CLARK`, `SIMPLE`) |
| `modifier_name` | no | `any` |

### `add_mirror(name, axis_x=…, axis_y=…, axis_z=…, mirror_object=…, use_clip=…, merge_threshold=…, modifier_name=…)`

Add a Mirror modifier -- model half an asset and get the other half free.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `axis_x` | no | `boolean` |
| `axis_y` | no | `boolean` |
| `axis_z` | no | `boolean` |
| `mirror_object` | no | Mirror across this object's origin instead of the object's own |
| `use_clip` | no | Stop vertices crossing the mirror plane |
| `merge_threshold` | no | `number` |
| `modifier_name` | no | `any` |

### `add_solidify(name, thickness=…, offset=…, use_even_offset=…, use_rim=…, modifier_name=…)`

Add a Solidify modifier to give a flat surface real thickness.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `thickness` | no | Shell thickness in units |
| `offset` | no | -1 grows inward, 0 both ways, 1 outward |
| `use_even_offset` | no | `boolean` |
| `use_rim` | no | `boolean` |
| `modifier_name` | no | `any` |

### `add_array(name, count=…, relative_offset=…, constant_offset=…, offset_object=…, merge_vertices=…, modifier_name=…)`

Add an Array modifier to repeat geometry (fences, stairs, pillars).

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `count` | no | `integer` |
| `relative_offset` | no | Offset as a multiple of the object's bounding box, e.g. [1.1, 0, 0] |
| `constant_offset` | no | Offset in Blender units; overrides relative offset |
| `offset_object` | no | Use this object's transform as the step (great for radial arrays with an Empty) |
| `merge_vertices` | no | `boolean` |
| `modifier_name` | no | `any` |

### `add_boolean(name, cutter, operation=…, solver=…, hide_cutter=…, modifier_name=…)`

Add a Boolean modifier to cut one object with another.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Object being cut |
| `cutter` | yes | Object used as the tool |
| `operation` | no | (allowed: `DIFFERENCE`, `UNION`, `INTERSECT`) |
| `solver` | no | EXACT is the reliable default; MANIFOLD is faster but needs watertight input (allowed: `EXACT`, `FLOAT`, `MANIFOLD`) |
| `hide_cutter` | no | Hide the cutter object afterwards |
| `modifier_name` | no | `any` |

### `add_decimate(name, ratio=…, decimate_type=…, triangulate=…, modifier_name=…)`

Add a Decimate modifier to reduce triangle count.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `ratio` | no | Fraction of faces to keep, e.g. 0.5 halves them |
| `decimate_type` | no | (allowed: `COLLAPSE`, `UNSUBDIV`, `DISSOLVE`) |
| `triangulate` | no | `boolean` |
| `modifier_name` | no | `any` |

### `add_weighted_normal(name, weight=…, mode=…, keep_sharp=…, modifier_name=…)`

Add a Weighted Normal modifier.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `weight` | no | `integer` |
| `mode` | no | (allowed: `FACE_AREA`, `CORNER_ANGLE`, `FACE_AREA_WITH_ANGLE`) |
| `keep_sharp` | no | `boolean` |
| `modifier_name` | no | `any` |

## Materials

Module: `server/blender_asset_mcp/tools/materials.py` (11 tools)

### `create_material(name, base_color=…, metallic=…, roughness=…, ior=…, alpha=…, emission_color=…, emission_strength=…, blend_method=…, use_backface_culling=…, assign_to=…, reuse_existing=…)`

Create a Principled BSDF material.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Material name |
| `base_color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `metallic` | no | 0 for non-metals, 1 for bare metal. Values in between are physically wrong for game PBR. |
| `roughness` | no | `any` |
| `ior` | no | Index of refraction; 1.45 glass, 1.5 plastic |
| `alpha` | no | Below 1 also needs blend_method='BLENDED' |
| `emission_color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `emission_strength` | no | `any` |
| `blend_method` | no | Transparency handling in EEVEE |
| `use_backface_culling` | no | `any` |
| `assign_to` | no | Objects to assign the new material to immediately |
| `reuse_existing` | no | Reuse a material of this name instead of failing |

### `get_material(name, include_nodes=…)`

A material's Principled BSDF values, render settings and users.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `include_nodes` | no | Include the full node graph |

### `set_material_properties(name, base_color=…, metallic=…, roughness=…, ior=…, alpha=…, emission_color=…, emission_strength=…, transmission=…, coat_weight=…, sheen_weight=…, specular_ior_level=…, blend_method=…, use_backface_culling=…)`

Update Principled BSDF properties on an existing material.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Material to change |
| `base_color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `metallic` | no | `any` |
| `roughness` | no | `any` |
| `ior` | no | `any` |
| `alpha` | no | `any` |
| `emission_color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `emission_strength` | no | `any` |
| `transmission` | no | `any` |
| `coat_weight` | no | `any` |
| `sheen_weight` | no | `any` |
| `specular_ior_level` | no | `any` |
| `blend_method` | no | `any` |
| `use_backface_culling` | no | `any` |

### `assign_material(material, names=…, replace=…, slot_index=…)`

Assign a material to objects.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | Material name |
| `names` | no | Object names. Omit to use the current selection. |
| `replace` | no | Clear existing slots first; False appends a slot |
| `slot_index` | no | Write into this existing slot instead |

### `remove_material(material, object=…, delete_datablock=…)`

Unassign a material from an object, or delete the material datablock.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | `string` |
| `object` | no | Remove the material from this object's slots |
| `delete_datablock` | no | Delete the material from the blend file entirely |

### `get_material_nodes(name)`

The material's full shader node graph: nodes, their socket values and every link. Read this before rewiring anything.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |

### `create_node(material, node_type, name=…, location=…, inputs=…)`

Add a shader node to a material.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | `string` |
| `node_type` | yes | Which shader node to add (allowed: `image_texture`, `normal_map`, `bump`, `mapping`, `tex_coord`, `uv_map`, `mix_color`, `mix_rgb`, `color_ramp`, `noise`, `checker`, `emission`, `hue_saturation`, `bright_contrast`, `invert`, `gamma`, `separate_color`, `value`, `rgb`, `map_range`, `attribute`, `principled`, `output`) |
| `name` | no | Name for the node; used to reference it in connect_nodes |
| `location` | no | [x, y] position in the shader editor |
| `inputs` | no | Default values for unlinked inputs, keyed by socket name, e.g. {"Scale": 12.0} |

### `set_node_inputs(material, node, inputs)`

Set default values on a node's unlinked input sockets, keyed by socket name.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | `string` |
| `node` | yes | `string` |
| `inputs` | yes | `object` |

### `connect_nodes(material, from_node, to_node, from_socket=…, to_socket=…, replace=…)`

Link one node's output to another node's input.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | `string` |
| `from_node` | yes | `string` |
| `to_node` | yes | `string` |
| `from_socket` | no | Output socket name, e.g. 'Color' |
| `to_socket` | no | Input socket name, e.g. 'Base Color' |
| `replace` | no | Drop any existing link into that input |

### `disconnect_node_input(material, node, socket)`

Remove every link feeding one input socket.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | `string` |
| `node` | yes | `string` |
| `socket` | yes | `string` |

### `delete_node(material, node, force=…)`

Delete a shader node. Refuses the Material Output node unless forced.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | `string` |
| `node` | yes | `string` |
| `force` | no | `boolean` |

## Textures

Module: `server/blender_asset_mcp/tools/textures.py` (5 tools)

### `load_image(filepath, name=…, role=…, colorspace=…, pack=…)`

Load an image file into Blender and report its metadata.

| Parameter | Required | Description |
|---|---|---|
| `filepath` | yes | Path to the image. Must be inside the workspace directory or next to the open .blend file. |
| `name` | no | Rename the image datablock |
| `role` | no | What the map is for; data maps (normal, roughness, metallic, ao) are set to Non-Color automatically |
| `colorspace` | no | Explicit colour space, e.g. 'sRGB' or 'Non-Color' |
| `pack` | no | Embed the image in the blend file |

### `create_image(name, width=…, height=…, color=…, alpha=…, colorspace=…)`

Create a blank generated image, for example as a bake target.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `width` | no | `integer` |
| `height` | no | `any` |
| `color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `alpha` | no | `boolean` |
| `colorspace` | no | `any` |

### `get_image(name)`

Metadata for one image datablock: resolution, depth, colour space, path.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |

### `create_image_texture_node(material, image=…, filepath=…, role=…, name=…, connect=…, connect_to=…, location=…, interpolation=…, extension=…)`

Add an Image Texture node and wire it into the material.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | Material to add the node to |
| `image` | no | Name of an already loaded image |
| `filepath` | no | Load this file instead (same path rules as load_image) |
| `role` | no | Determines the Principled input it is wired to and the colour space. 'normal' inserts a Normal Map node automatically. |
| `name` | no | `any` |
| `connect` | no | Wire it into the Principled BSDF |
| `connect_to` | no | Override the target socket, e.g. 'Base Color' |
| `location` | no | `any` |
| `interpolation` | no | `any` |
| `extension` | no | `any` |

### `set_node_image(material, node, image)`

Point an existing Image Texture node at a different image.

| Parameter | Required | Description |
|---|---|---|
| `material` | yes | `string` |
| `node` | yes | `string` |
| `image` | yes | `string` |

## UVs

Module: `server/blender_asset_mcp/tools/uv.py` (7 tools)

### `list_uv_layers(name)`

UV layers on a mesh, and which is active.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |

### `create_uv_layer(name, uv_name=…, make_active=…)`

Add a UV map. A mesh can hold at most 8 (a second one is the usual place for a lightmap).

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Mesh object name |
| `uv_name` | no | Name for the UV map |
| `make_active` | no | `boolean` |

### `set_active_uv_layer(name, uv_name, active_render=…)`

Choose which UV map is active.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `uv_name` | yes | `string` |
| `active_render` | no | Also make it the layer used at render time |

### `smart_uv_project(names=…, angle_limit=…, island_margin=…, correct_aspect=…, scale_to_bounds=…)`

Automatically unwrap meshes. The right first choice for a prop with no seams marked.

| Parameter | Required | Description |
|---|---|---|
| `names` | no | Object names. Omit to use the current selection. |
| `angle_limit` | no | Degrees; lower makes more, flatter islands |
| `island_margin` | no | Padding between islands; 0.02 is a safe default for textured game assets |
| `correct_aspect` | no | `boolean` |
| `scale_to_bounds` | no | `boolean` |

### `unwrap_selected(names=…, method=…, margin=…, fill_holes=…, correct_aspect=…)`

Unwrap along marked seams.

| Parameter | Required | Description |
|---|---|---|
| `names` | no | Object names. Omit to use the current selection. |
| `method` | no | (allowed: `ANGLE_BASED`, `CONFORMAL`, `MINIMUM_STRETCH`) |
| `margin` | no | `number` |
| `fill_holes` | no | `boolean` |
| `correct_aspect` | no | `boolean` |

### `mark_seams_by_angle(name, angle=…)`

Mark UV seams on sharp edges -- a decent preparation step before unwrap_selected on hard-surface models.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `angle` | no | Mark edges sharper than this as seams |

### `delete_uv_layer(name, uv_name)`

Delete a UV map from a mesh.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |
| `uv_name` | yes | `string` |

## Cameras

Module: `server/blender_asset_mcp/tools/camera.py` (6 tools)

### `create_camera(name=…, location=…, rotation=…, type=…, lens=…, fov=…, ortho_scale=…, clip_start=…, clip_end=…, look_at=…, look_at_object=…, set_active=…, collection=…)`

Create a camera.

| Parameter | Required | Description |
|---|---|---|
| `name` | no | `string` |
| `location` | no | [x, y, z] in Blender units |
| `rotation` | no | [x, y, z] euler rotation in DEGREES |
| `type` | no | (allowed: `PERSP`, `ORTHO`, `PANO`) |
| `lens` | no | Focal length in mm; 50 is neutral, 35 wider, 85 flatters a hero prop |
| `fov` | no | Field of view in degrees; overrides lens |
| `ortho_scale` | no | `any` |
| `clip_start` | no | `any` |
| `clip_end` | no | `any` |
| `look_at` | no | [x, y, z] in Blender units |
| `look_at_object` | no | Aim at this object's centre |
| `set_active` | no | Make it the scene's render camera |
| `collection` | no | `any` |

### `get_camera(name=…)`

A camera's transform and lens settings.

| Parameter | Required | Description |
|---|---|---|
| `name` | no | Camera name; omit for the active scene camera |

### `set_active_camera(name)`

Choose which camera the scene renders from.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |

### `set_camera_transform(name=…, location=…, rotation=…, lens=…, fov=…, clip_start=…, clip_end=…, ortho_scale=…, look_at=…, look_at_object=…)`

Move a camera and adjust its lens in one call.

| Parameter | Required | Description |
|---|---|---|
| `name` | no | Omit for the active camera |
| `location` | no | [x, y, z] in Blender units |
| `rotation` | no | [x, y, z] euler rotation in DEGREES |
| `lens` | no | `any` |
| `fov` | no | `any` |
| `clip_start` | no | `any` |
| `clip_end` | no | `any` |
| `ortho_scale` | no | `any` |
| `look_at` | no | [x, y, z] in Blender units |
| `look_at_object` | no | `any` |

### `look_at(name, target=…, target_object=…)`

Rotate an object so its -Z axis points at a target.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Object to aim -- usually a camera or a spot light |
| `target` | no | [x, y, z] in Blender units |
| `target_object` | no | Aim at this object's bounding-box centre |

### `frame_objects_with_camera(objects=…, camera=…, direction=…, margin=…, create=…, set_active=…)`

Position a camera so the given objects exactly fill the frame.

| Parameter | Required | Description |
|---|---|---|
| `objects` | no | Objects to fit in frame; omit for the selection, else all geometry |
| `camera` | no | Camera to move; omit for the active one |
| `direction` | no | Named viewing angle. 'three_quarter' reads best for inspecting a prop; 'front'/'left'/'top' are for checking proportions. |
| `margin` | no | Padding factor; 1.0 fills the frame exactly |
| `create` | no | Create an AI_PreviewCam if the scene has no camera |
| `set_active` | no | `boolean` |

## Lighting

Module: `server/blender_asset_mcp/tools/lighting.py` (6 tools)

### `create_light(type=…, name=…, location=…, rotation=…, energy=…, color=…, size=…, shadow_soft_size=…, spot_size=…, spot_blend=…, angle=…, look_at=…, look_at_object=…, collection=…)`

Create a light.

| Parameter | Required | Description |
|---|---|---|
| `type` | no | Light type (allowed: `POINT`, `SUN`, `AREA`, `SPOT`) |
| `name` | no | `any` |
| `location` | no | [x, y, z] in Blender units |
| `rotation` | no | [x, y, z] in DEGREES. Only matters for SUN, SPOT and AREA. |
| `energy` | no | Watts for POINT/SPOT/AREA (100-1000 is typical a few metres away); irradiance for SUN (1-5 is daylight) |
| `color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `size` | no | AREA light size; bigger means softer shadows |
| `shadow_soft_size` | no | POINT/SPOT radius; bigger means softer shadows |
| `spot_size` | no | SPOT cone angle in degrees |
| `spot_blend` | no | `any` |
| `angle` | no | SUN angular diameter in degrees; larger softens shadows |
| `look_at` | no | [x, y, z] in Blender units |
| `look_at_object` | no | `any` |
| `collection` | no | `any` |

### `set_light_properties(name, type=…, energy=…, color=…, size=…, shadow_soft_size=…, spot_size=…, spot_blend=…, angle=…, use_shadow=…, diffuse_factor=…, specular_factor=…)`

Update a light's settings. Angles are DEGREES.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Light object name |
| `type` | no | `any` |
| `energy` | no | `any` |
| `color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `size` | no | `any` |
| `shadow_soft_size` | no | `any` |
| `spot_size` | no | `any` |
| `spot_blend` | no | `any` |
| `angle` | no | `any` |
| `use_shadow` | no | `any` |
| `diffuse_factor` | no | `any` |
| `specular_factor` | no | `any` |

### `delete_light(name)`

Delete a light object and its data.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | `string` |

### `create_preview_lighting(objects=…, strength=…, world_strength=…, world_color=…, replace=…)`

Build a neutral three-point studio rig sized to the subject.

| Parameter | Required | Description |
|---|---|---|
| `objects` | no | Subject to light; omit to use all scene geometry |
| `strength` | no | Overall brightness multiplier |
| `world_strength` | no | Also set the world background strength for ambient fill; 0.2-0.5 keeps shadows from going black |
| `world_color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |
| `replace` | no | Rebuild the rig instead of stacking another one |

### `delete_preview_lighting()`

Remove the AI_PreviewLighting rig and its collection.

### `set_world_background(strength=…, color=…)`

Set the world background colour and strength.

| Parameter | Required | Description |
|---|---|---|
| `strength` | no | Ambient strength |
| `color` | no | [r, g, b] or [r, g, b, a], each 0..1 (linear) |

## Rendering

Module: `server/blender_asset_mcp/tools/render.py` (6 tools)

### `get_render_settings()`

Current render engine, resolution, samples and output format.

### `set_render_settings(engine=…, resolution_x=…, resolution_y=…, resolution_percentage=…, samples=…, file_format=…, film_transparent=…, exposure=…, view_transform=…, camera=…)`

Change the scene's persistent render settings.

| Parameter | Required | Description |
|---|---|---|
| `engine` | no | BLENDER_EEVEE is fast and fine for previews; CYCLES is slower and more accurate |
| `resolution_x` | no | `any` |
| `resolution_y` | no | `any` |
| `resolution_percentage` | no | `any` |
| `samples` | no | Render samples for the active engine |
| `file_format` | no | `any` |
| `film_transparent` | no | Render the background as alpha |
| `exposure` | no | `any` |
| `view_transform` | no | Colour management, e.g. 'AgX', 'Filmic', 'Standard'. 'Standard' shows raw material colours. |
| `camera` | no | `any` |

### `render_preview(objects=…, label=…, filename=…, size=…, resolution_x=…, resolution_y=…, samples=…, engine=…, direction=…, margin=…, camera=…, frame_all=…, transparent=…, view_transform=…, restore_camera=…)`

Render a preview image and return its absolute path.

| Parameter | Required | Description |
|---|---|---|
| `objects` | no | Objects to frame automatically. Omit and set frame_all=true to fit everything visible. |
| `label` | no | Short label used in the filename, e.g. 'crate_v2' |
| `filename` | no | Exact filename stem; overrides label |
| `size` | no | Square resolution. 512 is the fast default; go to 1024 only for a final check. |
| `resolution_x` | no | `any` |
| `resolution_y` | no | `any` |
| `samples` | no | More samples means less noise and a slower render |
| `engine` | no | `any` |
| `direction` | no | Viewing angle when auto-framing |
| `margin` | no | `number` |
| `camera` | no | Render from this camera instead of the active one |
| `frame_all` | no | Frame every visible object when `objects` is omitted |
| `transparent` | no | Transparent background |
| `view_transform` | no | Colour management for this render. 'Standard' (the default here) shows the colours the materials actually specify; Blender's usual 'AgX' desaturates heavily and makes materials hard to judge. The scene's own setting is restored afterwards. |
| `restore_camera` | no | Put an existing camera back where it was after framing. A camera the bridge created stays put. |

### `render_turntable(objects=…, views=…, label=…, size=…, samples=…, engine=…)`

Render the same subject from several angles at once.

| Parameter | Required | Description |
|---|---|---|
| `objects` | no | `any` |
| `views` | no | Angles to render |
| `label` | no | `string` |
| `size` | no | `integer` |
| `samples` | no | `integer` |
| `engine` | no | `any` |

### `list_previews(limit=…)`

Most recent preview renders on disk, newest first.

| Parameter | Required | Description |
|---|---|---|
| `limit` | no | `integer` |

### `read_preview_image(image_path)`

Return a rendered preview as an image so it can be looked at directly.

| Parameter | Required | Description |
|---|---|---|
| `image_path` | yes | Absolute path returned by render_preview, or just the filename of a file in workspace/previews |

## Save & Checkpoints

Module: `server/blender_asset_mcp/tools/files.py` (9 tools)

### `get_workspace_info()`

Where the bridge writes previews, checkpoints, exports and logs, plus the currently open .blend file and whether it has unsaved changes.

### `save_blend()`

Save the user's open .blend file in place.

### `save_blend_as(filename, category=…, switch_to_new=…, overwrite=…, compress=…)`

Save a copy of the scene into the workspace.

| Parameter | Required | Description |
|---|---|---|
| `filename` | yes | Filename stem, no path |
| `category` | no | Workspace subdirectory to save into (allowed: `checkpoints`, `exports`, `temp`) |
| `switch_to_new` | no | Make Blender adopt the new file as the open document. Off by default, so this saves a copy and leaves the user's file active. |
| `overwrite` | no | `boolean` |
| `compress` | no | `boolean` |

### `create_checkpoint(label=…)`

Save a timestamped checkpoint copy before risky work.

| Parameter | Required | Description |
|---|---|---|
| `label` | no | Short description of what you are about to do, e.g. 'before boolean cuts' |

### `list_checkpoints(limit=…)`

Checkpoints on disk, newest first.

| Parameter | Required | Description |
|---|---|---|
| `limit` | no | `integer` |

### `restore_checkpoint(checkpoint, confirm=…)`

Load a checkpoint, replacing the current session.

| Parameter | Required | Description |
|---|---|---|
| `checkpoint` | yes | Checkpoint filename from list_checkpoints |
| `confirm` | no | Must be true; restoring discards unsaved work |

### `undo(steps=…)`

Step back through Blender's undo history.

| Parameter | Required | Description |
|---|---|---|
| `steps` | no | `integer` |

### `redo(steps=…)`

Step forward through Blender's undo history.

| Parameter | Required | Description |
|---|---|---|
| `steps` | no | `integer` |

### `push_undo(label=…)`

Insert a named undo checkpoint so the user can step back to here.

| Parameter | Required | Description |
|---|---|---|
| `label` | no | Name for this undo step |

## Export

Module: `server/blender_asset_mcp/tools/export.py` (5 tools)

### `export_glb(filename, objects=…, apply_modifiers=…, export_materials=…, export_uvs=…, export_normals=…, export_tangents=…, export_animations=…, y_up=…, draco=…, selected_only=…, overwrite=…)`

Export to a single self-contained .glb file.

| Parameter | Required | Description |
|---|---|---|
| `filename` | yes | Filename stem; .glb is added for you |
| `objects` | no | Object names. Omit to use the current selection. |
| `apply_modifiers` | no | `boolean` |
| `export_materials` | no | `boolean` |
| `export_uvs` | no | `boolean` |
| `export_normals` | no | `boolean` |
| `export_tangents` | no | Needed by some engines for normal maps |
| `export_animations` | no | `boolean` |
| `y_up` | no | Convert Blender's Z-up to glTF's Y-up. Keep true unless you know the target wants Z-up. |
| `draco` | no | Draco mesh compression |
| `selected_only` | no | When `objects` is omitted: export the selection rather than the whole scene |
| `overwrite` | no | `boolean` |

### `export_gltf(filename, objects=…, apply_modifiers=…, export_materials=…, export_uvs=…, export_normals=…, export_tangents=…, export_animations=…, y_up=…, selected_only=…, overwrite=…)`

Export to .gltf with separate .bin and texture files.

| Parameter | Required | Description |
|---|---|---|
| `filename` | yes | Filename stem; .gltf is added |
| `objects` | no | Object names. Omit to use the current selection. |
| `apply_modifiers` | no | `boolean` |
| `export_materials` | no | `boolean` |
| `export_uvs` | no | `boolean` |
| `export_normals` | no | `boolean` |
| `export_tangents` | no | `boolean` |
| `export_animations` | no | `boolean` |
| `y_up` | no | `boolean` |
| `selected_only` | no | `boolean` |
| `overwrite` | no | `boolean` |

### `export_fbx(filename, objects=…, apply_modifiers=…, object_types=…, mesh_smooth_type=…, triangulate=…, export_animations=…, export_tangents=…, scale=…, axis_forward=…, axis_up=…, path_mode=…, embed_textures=…, selected_only=…, overwrite=…)`

Export to .fbx for Unreal or Unity pipelines.

| Parameter | Required | Description |
|---|---|---|
| `filename` | yes | Filename stem; .fbx is added |
| `objects` | no | Object names. Omit to use the current selection. |
| `apply_modifiers` | no | `boolean` |
| `object_types` | no | Defaults to MESH, EMPTY and ARMATURE |
| `mesh_smooth_type` | no | FACE suits Unreal; EDGE suits Unity (allowed: `OFF`, `FACE`, `EDGE`, `SMOOTH_GROUP`) |
| `triangulate` | no | `boolean` |
| `export_animations` | no | `boolean` |
| `export_tangents` | no | `boolean` |
| `scale` | no | `number` |
| `axis_forward` | no | (allowed: `X`, `Y`, `Z`, `-X`, `-Y`, `-Z`) |
| `axis_up` | no | (allowed: `X`, `Y`, `Z`, `-X`, `-Y`, `-Z`) |
| `path_mode` | no | COPY places texture files next to the .fbx (allowed: `AUTO`, `ABSOLUTE`, `RELATIVE`, `MATCH`, `STRIP`, `COPY`) |
| `embed_textures` | no | `boolean` |
| `selected_only` | no | `boolean` |
| `overwrite` | no | `boolean` |

### `export_obj(filename, objects=…, apply_modifiers=…, export_materials=…, export_uvs=…, export_normals=…, triangulate=…, selected_only=…)`

Export to .obj. Simple static geometry only -- no animation, no PBR.

| Parameter | Required | Description |
|---|---|---|
| `filename` | yes | Filename stem; .obj is added |
| `objects` | no | Object names. Omit to use the current selection. |
| `apply_modifiers` | no | `boolean` |
| `export_materials` | no | `boolean` |
| `export_uvs` | no | `boolean` |
| `export_normals` | no | `boolean` |
| `triangulate` | no | `boolean` |
| `selected_only` | no | `boolean` |

### `list_exports()`

Files in the workspace exports directory, newest first.

## Validation, Collision & LODs

Module: `server/blender_asset_mcp/tools/validation.py` (6 tools)

### `analyze_game_asset(objects=…, include_children=…, check_topology=…)`

Read-only report on an asset: object and mesh counts, vertices, triangles (base and after modifiers), materials, referenced textures, bounding dimensions, and a list of issues -- missing UVs, unapplied transforms, non-manifold geometry, objects with no material.

| Parameter | Required | Description |
|---|---|---|
| `objects` | no | Objects to analyse; omit for the selection, else the whole scene |
| `include_children` | no | Include child objects |
| `check_topology` | no | Run the bmesh topology pass (non-manifold edges, n-gons, degenerate faces). Slower on heavy meshes. |

### `validate_game_asset(objects=…, max_triangles=…, max_vertices=…, max_materials=…, max_objects=…, max_dimension=…, require_uvs=…, require_applied_transforms=…, require_materials=…, forbid_ngons=…, forbid_non_manifold=…, check_topology=…)`

Check an asset against explicit budgets and conventions.

| Parameter | Required | Description |
|---|---|---|
| `objects` | no | `any` |
| `max_triangles` | no | Triangle budget, counted after modifiers |
| `max_vertices` | no | `any` |
| `max_materials` | no | Material slots drive draw calls; engines usually want few |
| `max_objects` | no | `any` |
| `max_dimension` | no | Largest allowed bounding-box dimension in units |
| `require_uvs` | no | Fail if any mesh has no UV map |
| `require_applied_transforms` | no | Fail on unapplied rotation or scale |
| `require_materials` | no | `boolean` |
| `forbid_ngons` | no | Fail on faces with more than 4 sides |
| `forbid_non_manifold` | no | `boolean` |
| `check_topology` | no | `boolean` |

### `create_box_collision(name, padding=…, collision_name=…, parent_to_source=…, collection=…)`

Create a UCX_ box collider matching an object's bounding box.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Mesh object to build a collider for |
| `padding` | no | Extra margin around the bounding box |
| `collision_name` | no | Override the automatic UCX_<name>_01 name |
| `parent_to_source` | no | `boolean` |
| `collection` | no | `any` |

### `create_convex_collision(name, max_vertices=…, collision_name=…, parent_to_source=…, collection=…)`

Create a UCX_ convex hull collider.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Mesh object to build a collider for |
| `max_vertices` | no | Hull budget; engines prefer well under 32 |
| `collision_name` | no | `any` |
| `parent_to_source` | no | `boolean` |
| `collection` | no | `any` |

### `list_collision_objects()`

Every UCX_ collision object in the scene with its complexity.

### `create_lod(name, ratios=…, base_name=…, apply=…, triangulate=…, x_offset=…, collection=…)`

Generate an LOD chain by duplicating and decimating.

| Parameter | Required | Description |
|---|---|---|
| `name` | yes | Source mesh object |
| `ratios` | no | Face-keep ratio per level; the first is normally 1.0 for an untouched LOD0 |
| `base_name` | no | Base for the LOD names; defaults to the source object's name |
| `apply` | no | Bake the decimation. False leaves live Decimate modifiers you can still tune. |
| `triangulate` | no | `boolean` |
| `x_offset` | no | Spread the levels along X so you can render them side by side |
| `collection` | no | `any` |

## Advanced & Operations

Module: `server/blender_asset_mcp/tools/advanced.py` (6 tools)

### `execute_blender_python(code, return_expression=…, ignore_errors=…)`

Run Python inside Blender on the main thread. The escape hatch.

| Parameter | Required | Description |
|---|---|---|
| `code` | yes | Python source. bpy, bmesh, mathutils, math, random, Vector, Matrix, Euler, Quaternion, C (context) and D (data) are already in scope. |
| `return_expression` | no | Expression evaluated after the code runs; its value is returned as result_repr |
| `ignore_errors` | no | Report an exception in the result instead of failing the call |

### `evaluate_blender_expression(expression)`

Evaluate one Python expression in Blender and return its repr.

| Parameter | Required | Description |
|---|---|---|
| `expression` | yes | A single Python expression, e.g. len(bpy.data.objects) |

### `begin_operation(label, checkpoint=…, require_checkpoint=…, force=…)`

Open a named operation: an undo boundary plus a checkpoint.

| Parameter | Required | Description |
|---|---|---|
| `label` | yes | What this group of commands is doing, e.g. 'build wooden crate' |
| `checkpoint` | no | Save a checkpoint now. This is what makes cancel_operation reliable. |
| `require_checkpoint` | no | Fail if the checkpoint cannot be written, instead of continuing without one |
| `force` | no | Replace an operation that is already open |

### `end_operation()`

Close the open operation and summarise what changed.

### `cancel_operation(restore_checkpoint=…, undo_steps=…)`

Abandon the open operation and roll back.

| Parameter | Required | Description |
|---|---|---|
| `restore_checkpoint` | no | Restore from the operation's checkpoint. Defaults to true when one exists -- the only reliable rollback. |
| `undo_steps` | no | Undo steps to try when there is no checkpoint |

### `get_operation_status()`

Whether an operation is open, its label, elapsed time and checkpoint.

## Blender → Unreal Pipeline

Module: `server/blender_asset_mcp/tools/pipeline.py` (9 tools)

### `pipeline_status(check_blender=…, check_unreal=…)`

Show the asset pipeline configuration, quality profiles and library counts, and optionally check whether Blender and the configured Unreal MCP gateway are reachable. Read-only; safe to call first.

| Parameter | Required | Description |
|---|---|---|
| `check_blender` | no | Ping Blender through the bridge (default false) |
| `check_unreal` | no | Probe the configured existing Unreal MCP gateway and list its tools (default false) |

### `pipeline_validate_asset(asset_name, asset_type, profile=…, objects=…)`

Validate a Blender asset for Unreal handoff without exporting.

| Parameter | Required | Description |
|---|---|---|
| `asset_name` | yes | Asset name in lowercase snake_case, e.g. 'wooden_crate_01' |
| `asset_type` | yes | 'environment', 'character' (skeletal) or 'prop' |
| `profile` | no | Quality profile: prototype, standard, high or cinematic (defaults to the pipeline config, usually 'standard') |
| `objects` | no | Blender object names; omit to analyse/export the current selection, else the whole scene |

### `pipeline_export_asset(asset_name, asset_type, profile=…, asset_format=…, objects=…, export_animations=…, export_tangents=…, overwrite=…)`

Validate, export and package a Blender asset for Unreal.

| Parameter | Required | Description |
|---|---|---|
| `asset_name` | yes | Asset name in lowercase snake_case, e.g. 'wooden_crate_01' |
| `asset_type` | yes | 'environment', 'character' (skeletal) or 'prop' |
| `profile` | no | Quality profile: prototype, standard, high or cinematic (defaults to the pipeline config, usually 'standard') |
| `asset_format` | no | Mesh export format: 'fbx' (primary for Unreal), 'glb' or 'gltf' |
| `objects` | no | Blender object names; omit to analyse/export the current selection, else the whole scene |
| `export_animations` | no | Override animation export; defaults to true for characters and false otherwise |
| `export_tangents` | no | Override tangent export; defaults to true when a normal map is referenced |
| `overwrite` | no | Overwrite an existing export file |

### `pipeline_plan_unreal_import(asset_name, asset_type, profile=…, ue_version=…, rendering_api=…, nanite=…, parent_materials=…, allow_overwrite=…, force_reimport=…, build_lods=…)`

Generate the Unreal import request and Unreal Python script for an exported asset, without contacting Unreal.

| Parameter | Required | Description |
|---|---|---|
| `asset_name` | yes | Asset name in lowercase snake_case, e.g. 'wooden_crate_01' |
| `asset_type` | yes | 'environment', 'character' (skeletal) or 'prop' |
| `profile` | no | Quality profile: prototype, standard, high or cinematic (defaults to the pipeline config, usually 'standard') |
| `ue_version` | no | Target Unreal version for Nanite eligibility, e.g. '5.8.4'; optional |
| `rendering_api` | no | Target rendering API, e.g. 'dx12' or 'vulkan'; optional |
| `nanite` | no | Explicitly request Nanite for an eligible static mesh (never enabled automatically) |
| `parent_materials` | no | Optional map of material name -> existing parent material content path (/Game/...); no parent materials are invented |
| `allow_overwrite` | no | Allow replacing assets inside this asset's own destination folder |
| `force_reimport` | no | Re-import even when the fingerprint already matches the imported fingerprint |
| `build_lods` | no | Ask Unreal to build static-mesh LODs from the profile's LOD budget |

### `pipeline_request_unreal_import(asset_name, asset_type, profile=…, ue_version=…, rendering_api=…, nanite=…, parent_materials=…, allow_overwrite=…, force_reimport=…, build_lods=…)`

Plan the import, then request it through the *existing* Unreal MCP.

| Parameter | Required | Description |
|---|---|---|
| `asset_name` | yes | Asset name in lowercase snake_case, e.g. 'wooden_crate_01' |
| `asset_type` | yes | 'environment', 'character' (skeletal) or 'prop' |
| `profile` | no | Quality profile: prototype, standard, high or cinematic (defaults to the pipeline config, usually 'standard') |
| `ue_version` | no | Target Unreal version for Nanite eligibility; optional |
| `rendering_api` | no | Target rendering API for Nanite eligibility; optional |
| `nanite` | no | Explicitly request Nanite for an eligible static mesh (never enabled automatically) |
| `parent_materials` | no | Optional map of material name -> existing parent material content path (/Game/...) |
| `allow_overwrite` | no | Allow replacing assets inside this asset's own destination folder |
| `force_reimport` | no | Re-import even when the fingerprint already matches the imported fingerprint |
| `build_lods` | no | Ask Unreal to build static-mesh LODs from the profile's LOD budget |

### `pipeline_record_import_result(asset_name, asset_type, report=…, report_path=…)`

Record and verify the Unreal-side import result for an asset.

| Parameter | Required | Description |
|---|---|---|
| `asset_name` | yes | Asset name in lowercase snake_case, e.g. 'wooden_crate_01' |
| `asset_type` | yes | 'environment', 'character' (skeletal) or 'prop' |
| `report` | no | Verification report object produced by the Unreal import script (status/imported/issues/...) |
| `report_path` | no | Path to the verification report JSON; defaults to Manifests/<asset>.unreal_report.json |

### `pipeline_run_feedback_loop(asset_name, asset_type, profile=…, asset_format=…, objects=…, max_retries=…, auto_fix=…, execute_unreal=…, ue_version=…, rendering_api=…, nanite=…, parent_materials=…, allow_overwrite=…, force_reimport=…, build_lods=…, export_animations=…, export_tangents=…, overwrite=…)`

Run the bounded two-way feedback loop: validate -> export -> request Unreal import -> verify -> correct.

| Parameter | Required | Description |
|---|---|---|
| `asset_name` | yes | Asset name in lowercase snake_case, e.g. 'wooden_crate_01' |
| `asset_type` | yes | 'environment', 'character' (skeletal) or 'prop' |
| `profile` | no | Quality profile: prototype, standard, high or cinematic (defaults to the pipeline config, usually 'standard') |
| `asset_format` | no | Mesh export format: 'fbx' (primary), 'glb' or 'gltf' |
| `objects` | no | Blender object names; omit to analyse/export the current selection, else the whole scene |
| `max_retries` | no | Additional attempts after the first (0..5); defaults to the pipeline config (usually 2) |
| `auto_fix` | no | Automatically apply only safe Blender fixes (apply transforms, smart UV project) between attempts |
| `execute_unreal` | no | Request the import through the configured existing Unreal MCP gateway after export (false only plans the import artifacts) |
| `ue_version` | no | Target Unreal version for Nanite eligibility, e.g. '5.8.4'; optional |
| `rendering_api` | no | Target rendering API for Nanite eligibility, e.g. 'dx12'; optional |
| `nanite` | no | Explicit opt-in for Nanite on eligible static meshes |
| `parent_materials` | no | Optional material name -> /Game/... parent material |
| `allow_overwrite` | no | Allow replacing assets inside the asset's own destination folder |
| `force_reimport` | no | Re-import even when the fingerprint is unchanged |
| `build_lods` | no | Ask Unreal to build static-mesh LODs |
| `export_animations` | no | Override animation export; defaults to true for characters and false otherwise |
| `export_tangents` | no | Override tangent export; defaults to true when a normal map is referenced |
| `overwrite` | no | Overwrite an existing export file |

### `pipeline_get_manifest(asset_name, asset_type=…)`

Return the machine-readable manifest for an asset (identity, quality profile, packaged files, per-stage validation status, content fingerprint, Unreal import status/issues and history). Read-only.

| Parameter | Required | Description |
|---|---|---|
| `asset_name` | yes | Asset name in lowercase snake_case, e.g. 'wooden_crate_01' |
| `asset_type` | no | Optional category hint; omit to search all categories |

### `pipeline_list_assets(category=…)`

List assets in the pipeline library with their validation overall, Unreal import status and fingerprint. Read-only.

| Parameter | Required | Description |
|---|---|---|
| `category` | no | 'Environment', 'Characters' or 'Props'; omit for all categories |
