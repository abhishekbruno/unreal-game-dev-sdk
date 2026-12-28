"""AI Bridge -- a localhost bridge that lets an MCP server drive Blender.

Architecture
------------
    MCP client (Claude Code, Claude Desktop, Cursor, ...)
      -> blender_asset_mcp         (MCP stdio server, no bpy)
      -> TCP 127.0.0.1:9876        (newline delimited JSON)
      -> bridge.py                 (socket threads, no bpy)
      -> command queue
      -> bpy.app.timers pump       (Blender main thread)
      -> dispatch.py -> handlers/  (the only code that touches bpy)

The listener binds to 127.0.0.1 only, and no code path in this add-on runs shell
commands or spawns subprocesses.
"""

import secrets

import bpy

from . import bridge, const, dispatch, handlers, workspace

# Importing handlers populates dispatch.ACTIONS.
_ = handlers


# --------------------------------------------------------------------------
# Preferences
# --------------------------------------------------------------------------

class AIBRIDGE_Preferences(bpy.types.AddonPreferences):
    bl_idname = const.PACKAGE

    workspace_root: bpy.props.StringProperty(
        name="Workspace",
        description=(
            "Directory for previews, checkpoints, exports and logs. Leave "
            "empty to use ~/blender-asset-mcp/workspace"
        ),
        subtype="DIR_PATH",
        default="",
    )

    allow_outside_reads: bpy.props.BoolProperty(
        name="Allow reads outside workspace",
        description=(
            "Permit load_image and similar actions to read files from anywhere "
            "on disk. Off by default: reads are limited to the workspace and "
            "the folder of the open .blend file"
        ),
        default=False,
    )

    auth_token: bpy.props.StringProperty(
        name="Access token",
        description=(
            "Optional. When set, the MCP server must send the same value "
            "(BLENDER_MCP_TOKEN environment variable), so other local programs "
            "cannot drive Blender. Restart the bridge after changing it"
        ),
        subtype="PASSWORD",
        default="",
    )

    autostart: bpy.props.BoolProperty(
        name="Start bridge when Blender loads",
        description="Start listening on 127.0.0.1:9876 automatically",
        default=False,
    )

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "workspace_root")
        layout.prop(self, "autostart")

        box = layout.box()
        box.label(text="Security", icon="LOCKED")
        box.label(text=f"Listener is bound to {const.HOST}:{const.PORT} "
                       "(localhost only).")
        row = box.row(align=True)
        row.prop(self, "auth_token")
        row.operator("aibridge.generate_token", text="", icon="FILE_REFRESH")
        if not self.auth_token:
            box.label(text="No token: any program on this computer can send "
                           "commands.", icon="INFO")
        box.prop(self, "allow_outside_reads")
        if self.allow_outside_reads:
            box.label(text="Any local file can be read by the agent.",
                      icon="ERROR")

        row = layout.row()
        row.label(text=f"Resolved workspace: {workspace.root()}")


def _prefs(context=None):
    context = context or bpy.context
    addon = context.preferences.addons.get(const.PACKAGE)
    return getattr(addon, "preferences", None) if addon else None


# --------------------------------------------------------------------------
# Operators
# --------------------------------------------------------------------------

class AIBRIDGE_OT_start(bpy.types.Operator):
    bl_idname = "aibridge.start"
    bl_label = "Start Bridge"
    bl_description = "Start listening for MCP commands on 127.0.0.1:9876"

    def execute(self, context):
        ok, message = bridge.start()
        self.report({"INFO"} if ok else {"ERROR"}, message)
        return {"FINISHED"} if ok else {"CANCELLED"}


class AIBRIDGE_OT_stop(bpy.types.Operator):
    bl_idname = "aibridge.stop"
    bl_label = "Stop Bridge"
    bl_description = "Stop accepting MCP commands"

    def execute(self, context):
        ok, message = bridge.stop()
        self.report({"INFO"} if ok else {"WARNING"}, message)
        return {"FINISHED"}


class AIBRIDGE_OT_checkpoint(bpy.types.Operator):
    bl_idname = "aibridge.checkpoint"
    bl_label = "Create Checkpoint"
    bl_description = ("Save a timestamped copy of this scene into "
                      "workspace/checkpoints. Your own .blend file is not "
                      "touched")

    label: bpy.props.StringProperty(name="Label", default="manual")

    def execute(self, context):
        from .handlers.files import create_checkpoint
        try:
            result = create_checkpoint({"label": self.label})
        except Exception as exc:
            self.report({"ERROR"}, f"Checkpoint failed: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Saved {result['relative_path']}")
        return {"FINISHED"}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=300)


class AIBRIDGE_OT_open_workspace(bpy.types.Operator):
    bl_idname = "aibridge.open_workspace"
    bl_label = "Open Workspace"
    bl_description = "Open the workspace folder in your file browser"

    subdirectory: bpy.props.StringProperty(default="")

    def execute(self, context):
        path = workspace.ensure_tree()
        if self.subdirectory:
            path = path / self.subdirectory
            path.mkdir(parents=True, exist_ok=True)
        # wm.path_open is Blender's own "reveal in file browser"; it is a UI
        # affordance for the user and is not reachable over the bridge.
        bpy.ops.wm.path_open(filepath=str(path))
        return {"FINISHED"}


class AIBRIDGE_OT_generate_token(bpy.types.Operator):
    bl_idname = "aibridge.generate_token"
    bl_label = "Generate Token"
    bl_description = ("Create a random access token and copy it to the "
                      "clipboard. Restart the bridge to apply it")

    def execute(self, context):
        prefs = _prefs(context)
        if prefs is None:
            return {"CANCELLED"}
        prefs.auth_token = secrets.token_urlsafe(24)
        context.window_manager.clipboard = prefs.auth_token
        self.report({"INFO"}, "Token generated and copied. Set it as "
                              "BLENDER_MCP_TOKEN for the MCP server.")
        return {"FINISHED"}


class AIBRIDGE_OT_copy_status(bpy.types.Operator):
    bl_idname = "aibridge.copy_status"
    bl_label = "Copy Status"
    bl_description = "Copy bridge status to the clipboard for troubleshooting"

    def execute(self, context):
        status = bridge.status()
        text = "\n".join(f"{k}: {v}" for k, v in status.items())
        text += f"\nworkspace: {workspace.root()}"
        context.window_manager.clipboard = text
        self.report({"INFO"}, "Bridge status copied")
        return {"FINISHED"}


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------

class AIBRIDGE_PT_panel(bpy.types.Panel):
    bl_label = "AI Bridge"
    bl_idname = "AIBRIDGE_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AI Bridge"

    def draw(self, context):
        layout = self.layout
        status = bridge.status()

        header = layout.row(align=True)
        if status["running"]:
            header.label(text=f"Running  {status['host']}:{status['port']}",
                         icon="CHECKMARK")
        else:
            header.label(text="Stopped", icon="CANCEL")
        header.label(text=f"v{const.BRIDGE_VERSION}")

        row = layout.row(align=True)
        if status["running"]:
            row.operator("aibridge.stop", icon="PAUSE")
        else:
            row.operator("aibridge.start", icon="PLAY")

        if status["listen_error"]:
            layout.label(text=status["listen_error"][:48], icon="ERROR")

        column = layout.column(align=True)
        column.scale_y = 0.85
        column.label(text=f"Scene: {context.scene.name}")
        blend = bpy.data.filepath
        column.label(text=f"File: {bpy.path.basename(blend) if blend else 'unsaved'}")
        column.label(text=f"Commands: {status['command_count']}")

        if status["last_command"]:
            icon = "CHECKMARK" if status["last_command_ok"] else "ERROR"
            column.label(text=f"Last: {status['last_command']}", icon=icon)
        if status["last_error"]:
            box = layout.box()
            box.scale_y = 0.8
            box.label(text="Last error", icon="ERROR")
            for line in _wrap(status["last_error"], 34)[:3]:
                box.label(text=line)

        layout.separator()
        actions = layout.column(align=True)
        actions.operator("aibridge.checkpoint", icon="FILE_TICK")
        actions.operator("aibridge.open_workspace", icon="FILE_FOLDER")


class AIBRIDGE_PT_workspace(bpy.types.Panel):
    bl_label = "Workspace"
    bl_idname = "AIBRIDGE_PT_workspace"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AI Bridge"
    bl_parent_id = "AIBRIDGE_PT_panel"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        root = workspace.root()
        column = layout.column(align=True)
        column.scale_y = 0.85
        for line in _wrap(str(root), 34):
            column.label(text=line)

        row = layout.row(align=True)
        row.operator("aibridge.open_workspace", text="Previews").subdirectory = "previews"
        row.operator("aibridge.open_workspace", text="Exports").subdirectory = "exports"
        row = layout.row(align=True)
        row.operator("aibridge.open_workspace",
                     text="Checkpoints").subdirectory = "checkpoints"
        row.operator("aibridge.open_workspace", text="Logs").subdirectory = "logs"

        layout.operator("aibridge.copy_status", icon="COPYDOWN")


def _wrap(text, width):
    text = str(text)
    return [text[i:i + width] for i in range(0, len(text), width)] or [""]


# --------------------------------------------------------------------------
# Registration
# --------------------------------------------------------------------------

classes = (
    AIBRIDGE_Preferences,
    AIBRIDGE_OT_start,
    AIBRIDGE_OT_stop,
    AIBRIDGE_OT_checkpoint,
    AIBRIDGE_OT_open_workspace,
    AIBRIDGE_OT_generate_token,
    AIBRIDGE_OT_copy_status,
    AIBRIDGE_PT_panel,
    AIBRIDGE_PT_workspace,
)


def _autostart():
    prefs = _prefs()
    if prefs is not None and prefs.autostart and not bridge.STATE["running"]:
        ok, message = bridge.start()
        print(f"[AI Bridge] autostart: {message}")
    return None


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    try:
        workspace.ensure_tree()
    except Exception as exc:
        print(f"[AI Bridge] could not prepare workspace: {exc}")
    print(f"[AI Bridge] {const.BRIDGE_VERSION} registered with "
          f"{len(dispatch.ACTIONS)} actions")
    bpy.app.timers.register(_autostart, first_interval=0.5)


def unregister():
    try:
        bridge.stop()
    except Exception:
        pass
    for cls in reversed(classes):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
