# Agent guide

How to use the Blender toolkit well. Written for the agent; useful to humans
who want to know what it is being told.

---

## The one rule that matters

**Do not claim an asset looks correct unless you have rendered it and looked at
the image.**

Vertex counts prove nothing about shape. A cube with 12 triangles and a mangled
boolean with 12 triangles are indistinguishable in statistics and obvious in a
render. `render_preview` returns `image_path`; open it with your file-reading
tool and actually look. If you have not rendered, say so rather than implying
you checked.

Things only a render shows:

- proportions that are wrong in a way the numbers do not reveal
- inverted or inconsistent normals (black or inside-out shading)
- a material that reads as plastic when you wanted metal
- geometry hidden inside other geometry
- a boolean that cut the wrong volume
- an asset that is fine from the front and hollow from the back

---

## The loop

```
get_scene_info                  what is already here?
begin_operation("…")            undo boundary + checkpoint
  create/model                  primitives, meshes, modifiers
  create_material + assign
  smart_uv_project              if it will be textured
  analyze_game_asset            do the numbers match intent?
  create_preview_lighting       if the scene has no lighting
  render_preview                → image_path
  LOOK AT THE IMAGE
  fix → render again            until it is right
  validate_game_asset           against the user's budgets
end_operation
save_blend / export_glb         only when asked
```

Steps you can skip when the task is trivial ("add a cube at the origin"). Steps
you should not skip when you are building something.

---

## Getting started in an unfamiliar scene

`get_scene_info` first, every time. It costs one call and tells you object
names, counts, the active camera, existing materials and collections, and the
scene's world bounds. Guessing an object's name costs a failed round trip;
`get_object` on a name that does not exist returns near-miss suggestions, but
reading first is cheaper.

Do not assume the scene is empty, and do not delete or modify objects the user
did not ask you to touch.

---

## Units and conventions

| | |
|---|---|
| Rotation | **DEGREES** in every tool. Blender stores radians; the bridge converts |
| Color | `[r, g, b]` or `[r, g, b, a]`, floats **0..1, linear**. Not 0–255, not hex |
| Length | Blender units, 1 unit = 1 metre by default |
| Identity | Object names, unique per file |
| Light power | Watts for POINT/SPOT/AREA (100–1000 is typical a few metres out); irradiance for SUN (1–5 is daylight) |

A common mistake: passing `[200, 120, 60]` as a colour. That is 200× over-bright
white. Convert sRGB bytes to linear first, or just pick values in 0..1.

---

## Modelling

Prefer primitives plus modifiers over hand-built vertex lists. `create_mesh`
exists for shapes you genuinely need to specify vertex by vertex; it validates
every index before creating anything.

A reliable hard-surface recipe:

```
create_primitive(primitive="cube", name="Crate", size=1.0)
add_bevel(name="Crate", width=0.02, segments=2, angle_limit=30, harden_normals=True)
shade_smooth(names=["Crate"], auto_smooth_angle=30)
add_weighted_normal(name="Crate")        # last in the stack
```

That gives edges that catch light without the faceted look, and the shading
survives export.

**Booleans make messy topology.** After `add_boolean`, run
`analyze_game_asset` and look at the render before you apply it. The cutter is
hidden automatically; delete it when you are done.

Modifiers stay live until you `apply_modifier`. Live is better while iterating —
you can retune `add_bevel`'s width without rebuilding. Apply only when you need
the baked geometry.

---

## Materials

`create_material` covers the common case in one call:

```
create_material(name="CrateWood", base_color=[0.35, 0.20, 0.09],
                roughness=0.75, metallic=0.0, assign_to=["Crate"])
```

For game PBR, `metallic` should be 0 or 1 — values in between are physically
wrong and read as muddy. `roughness` does most of the work: 0.2 is polished,
0.5 satin, 0.8 rough.

For textures: `load_image` then `create_image_texture_node(role=...)`. The role
sets the colour space and the wiring — `role="normal"` marks the image
Non-Color and routes it through a Normal Map node, which is what a game normal
map needs. Get that wrong and the render will look subtly, confusingly flat.

For anything more involved, read `get_material_nodes` first, then use
`create_node` / `connect_nodes`. Do not guess socket names; the node listing
gives you the exact ones.

---

## Seeing your work

`render_preview` is cheap. 512×512 at 32 samples in EEVEE takes well under a
second for a prop. Render early and often.

```
create_preview_lighting(objects=["Crate"], world_strength=0.3)
render_preview(objects=["Crate"], direction="three_quarter", label="crate_v1")
```

- It auto-frames the objects you name and creates an `AI_PreviewCam` if the
  scene has no camera.
- It moves an existing camera only for the render, then puts it back.
- It uses the `Standard` view transform so material colours read truly;
  Blender's default AgX desaturates hard enough to make a brown look grey.
- Scene render settings are restored afterwards.

`create_preview_lighting` builds a three-point rig scaled to the subject, so it
works the same on a 20 cm bolt and a 20 m building. Safe to re-run — it replaces
the previous rig rather than stacking another.

**Use `render_turntable` when the shape is not trivial.** One view hides a lot;
`views=["front", "three_quarter", "left", "top"]` catches asymmetry, hollow
backs and misplaced parts in a single call.

Angle cheat sheet: `front`/`left`/`top` for proportion and alignment checks,
`three_quarter` for how it actually reads, `hero` for a flattering shot, `iso`
for a technical overview.

---

## Checking against budgets

`analyze_game_asset` is read-only and tells you: triangles (base and after
modifiers — the second is what ships), materials, referenced textures, bounding
dimensions, and a list of issues (missing UVs, unapplied transforms,
non-manifold geometry, objects with no material).

`validate_game_asset` turns that into pass/fail against constraints you set:

```
validate_game_asset(objects=["Crate"], max_triangles=2000, max_materials=1,
                    require_uvs=True, require_applied_transforms=True)
```

Neither tool modifies anything — that is deliberate. When validation finds a
problem, fix it explicitly with the relevant tool so the user can see what
changed.

Typical fixes:

| Finding | Fix |
|---|---|
| `missing_uvs` | `smart_uv_project` |
| `unapplied_transforms` | `apply_transforms` |
| over triangle budget | `add_decimate`, or `create_lod` for a proper chain |
| `non_manifold` | `mesh_cleanup`, then `recalculate_normals` |
| `no_material` | `create_material` + `assign_material` |

---

## Safety and rollback

`begin_operation(label)` opens an undo boundary **and writes a checkpoint**.
That checkpoint is what makes `cancel_operation` reliable — undo alone is
best-effort, because Blender's undo stack is UI history and reverses whatever
happened last, including the user's own edits.

So: wrap real work in `begin_operation` / `end_operation`, and leave
`checkpoint=true`.

`cancel_operation` with a checkpoint **reloads it, discarding everything since
begin_operation** — including any edits the user made in that window. Do not
call it casually; prefer fixing the specific problem.

Checkpoints never touch the user's `.blend` file: they are copies written to
`workspace/checkpoints`, and `bpy.data.filepath` keeps pointing at the user's
document.

Tools that are destructive and say so: `delete_object(s)`, `apply_modifier`,
`apply_all_modifiers`, `apply_transforms`, `join_objects`, `mesh_cleanup`,
`triangulate_mesh`, `restore_checkpoint`.

Do not `save_blend` or export unless asked. Saving is the user's decision.

---

## Collision and LODs

`create_box_collision` builds a `UCX_<name>_01` box in the object's local space,
so a rotated asset gets a tight oriented box rather than a loose world-aligned
one. Use it whenever a box will do — it is the cheapest shape at runtime.

`create_convex_collision` builds a hull and decimates it toward `max_vertices`,
then re-hulls so the result stays convex. Engines prefer well under 32 vertices.

`create_lod(name="Crate", ratios=[1.0, 0.5, 0.25])` produces `Crate_LOD0`,
`Crate_LOD1`, `Crate_LOD2` and **never modifies the source**. Check the returned
per-level triangle counts: if LOD1 saved almost nothing, the source was already
low-poly and the chain is not worth shipping.

---

## The escape hatch

`execute_blender_python` runs on Blender's main thread with `bpy`, `bmesh`,
`mathutils`, `math`, `random`, `Vector`, `Matrix`, `Euler`, `Quaternion`, `C`
and `D` in scope. Assign to `result` to send a value back.

Reach for it when the structured tools genuinely cannot express the task:
bmesh surgery, geometry nodes, an uncommon operator, a bulk edit across many
objects. Prefer the structured tools when they fit — they validate inputs,
convert units, and return results you can act on without parsing.

It is trusted local execution in the user's own Blender. There is no shell
tool, no subprocess and no outbound network in this bridge; do not try to build
one with it.

If you are about to run a long loop of `execute_blender_python` calls, write one
script instead — each call is a round trip, and each one blocks Blender's main
thread while it runs.

---

## Failure modes worth knowing

**Blocked main thread.** Every command runs on Blender's main thread. A heavy
boolean or a 4K Cycles render freezes the UI and queues everything behind it.
Keep previews small; escalate resolution only for a final check.

**`bridge_unreachable`.** Blender is closed, the add-on is disabled, or the
bridge was never started. Tell the user to press **N** in the 3D viewport and
click **Start Bridge** — do not retry in a loop.

**`timeout`.** The command may still be running in Blender. Do not assume it
failed and re-issue it; check with `get_scene_info` first.

**Stale selection.** Tools that default to "the selection" will happily act on
whatever the user last clicked. Pass explicit object names, or call
`deselect_all` first.

**`multi_user_data`.** Linked duplicates share mesh data, so applying a
transform or a modifier would change every copy. The tool refuses and tells
you; pass `force_multi_user=true` only if making it independent is what you
want.

**`socket_linked`.** You tried to set a material property that a texture node
drives. Edit the node, or `disconnect_node_input` first.

---

## Reporting back

Say what you did, what the render showed, and what you did not check. "Rendered
at 512×512 from three-quarter and front; the bevel reads well, the back face is
untextured" is useful. "The crate looks great" after zero renders is not, and is
the specific thing this guide exists to prevent.
