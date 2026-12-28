"""Test doubles for the Blender -> Unreal pipeline tests.

* ``FakeBlender`` implements the small ``BlenderGateway`` interface and mimics
  the response shapes of the real extension handlers, without Blender.
* ``FakeUnrealGateway`` mimics the existing Unreal MCP gateway transport.
* ``fake_unreal_module`` builds a stand-in for Unreal's ``unreal`` Python module
  so the *generated import script itself* can be executed and verified in a
  simulated editor. This is a test double: it does not prove behaviour inside a
  real Unreal Editor.
"""

from __future__ import annotations

import json
import struct
import sys
import types
from pathlib import Path

# ---------------------------------------------------------------------------
# Binary fixtures
# ---------------------------------------------------------------------------

def fbx_bytes() -> bytes:
    """Minimal byte string with a valid binary FBX header (version 7400)."""
    return b"Kaydara FBX Binary  \x00\x1a\x00" + struct.pack("<I", 7400) + b"\x00" * 64


def png_bytes(width: int = 128, height: int = 128) -> bytes:
    """Minimal byte string with a valid PNG signature + IHDR dimensions."""
    return (
        b"\x89PNG\r\n\x1a\n"
        + struct.pack(">I", 13)
        + b"IHDR"
        + struct.pack(">II", width, height)
        + b"\x08\x06\x00\x00\x00"
    )


def jpeg_bytes(width: int = 64, height: int = 64) -> bytes:
    """Minimal JPEG: SOI, APP0-ish segment, SOF0 with dimensions, EOI."""
    sof0 = b"\xff\xc0" + struct.pack(">HBHHBB", 11, 8, height, width, 1, 1) + b"\x00"
    return b"\xff\xd8" + b"\xff\xe0" + struct.pack(">H", 4) + b"JF" + sof0 + b"\xff\xd9"


def glb_bytes() -> bytes:
    body = b"{}"
    total = 12 + 8 + len(body)
    return struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I", len(body)) + b"JSON" + body


def write_png(path: Path, width: int = 128, height: int = 128) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes(width, height))
    return path


def write_jpeg(path: Path, width: int = 64, height: int = 64) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(jpeg_bytes(width, height))
    return path


# ---------------------------------------------------------------------------
# Fake Blender gateway
# ---------------------------------------------------------------------------

def make_object(
    name: str,
    *,
    mesh: bool = True,
    vertices: int = 8,
    triangles: int = 12,
    transforms_applied: bool = True,
    negative_scale: bool = False,
    has_uvs: bool = True,
    material: bool = True,
    ngons: int = 0,
    non_manifold: int = 0,
    degenerate: int = 0,
    loose_vertices: int = 0,
    is_lod: bool = False,
) -> dict:
    return {
        "name": name, "mesh": mesh, "vertices": vertices, "triangles": triangles,
        "transforms_applied": transforms_applied, "negative_scale": negative_scale,
        "has_uvs": has_uvs, "material": material, "ngons": ngons,
        "non_manifold": non_manifold, "degenerate": degenerate,
        "loose_vertices": loose_vertices, "is_lod": is_lod,
    }


def make_image(
    name: str,
    filepath: str | Path | None,
    *,
    packed: bool = False,
    materials: list[str] | None = None,
) -> dict:
    return {
        "name": name,
        "filepath": str(filepath) if filepath is not None else "",
        "size": [128, 128],
        "colorspace": "sRGB",
        "is_packed": packed,
        "has_data": True,
        "materials": list(materials if materials is not None else []),
    }


class FakeBlender:
    """In-process stand-in for ``ExistingMcpBlenderGateway``."""

    def __init__(
        self,
        workspace: str | Path,
        *,
        objects: list[dict] | None = None,
        materials: list[str] | None = None,
        images: list[dict] | None = None,
        offline: bool = False,
        version: str = "5.2.2",
    ) -> None:
        self.workspace = Path(workspace)
        self.objects = objects if objects is not None else [make_object("SM_crate_01")]
        self.materials = list(materials) if materials is not None else ["M_wood"]
        self.images = list(images or [])
        self.offline = bool(offline)
        self.version = version
        self.calls: list[tuple[str, dict]] = []
        self.export_fail: dict | str | None = None
        self.corrupt_export = False
        self.sidecar_images: list[str] = []

    # -- helpers -----------------------------------------------------------
    def called(self, tool: str) -> list[dict]:
        return [params for name, params in self.calls if name == tool]

    def _offline(self) -> dict:
        return {"ok": False, "error": "Could not reach the Blender bridge.",
                "error_type": "bridge_unreachable"}

    def _mesh_objects(self, objects: list[str] | None) -> list[dict]:
        if objects:
            wanted = set(objects)
            return [o for o in self.objects if o["mesh"] and o["name"] in wanted]
        return [o for o in self.objects if o["mesh"]]

    def _scope(self, params: dict) -> list[dict]:
        names = params.get("objects")
        if names:
            return [o for o in self.objects if o["name"] in set(names)]
        return list(self.objects)

    # -- gateway -----------------------------------------------------------
    def call(self, tool: str, **params) -> dict:
        self.calls.append((tool, dict(params)))
        if self.offline:
            return self._offline()
        handler = getattr(self, f"_tool_{tool}", None)
        if handler is None:
            return {"ok": False, "error": f"FakeBlender has no handler for {tool}",
                    "error_type": "unknown_tool"}
        return handler(**params)

    # -- tools -------------------------------------------------------------
    def _tool_ping_blender(self) -> dict:
        return {"ok": True, "pong": True, "version": self.version}

    def _tool_get_blender_version(self) -> dict:
        return {"ok": True, "version_string": self.version}

    def _tool_analyze_game_asset(self, objects=None, include_children=True,
                                 check_topology=True) -> dict:
        scope = self._scope({"objects": objects})
        meshes = [o for o in scope if o["mesh"] and not o["is_lod"]]
        if not scope:
            return {"ok": False, "error": "The scene is empty.", "error_type": "no_target_objects"}
        mesh_materials = self.materials if any(o["material"] for o in meshes) else []
        per_object = []
        for o in scope:
            per_object.append({
                "name": o["name"], "type": "MESH" if o["mesh"] else "EMPTY",
                "vertex_count": o["vertices"], "triangle_count": o["triangles"],
                "transform": {
                    "transforms_applied": o["transforms_applied"],
                    "negative_scale": o["negative_scale"],
                    "non_uniform_scale": False,
                },
                "topology": {
                    "non_manifold_edges": o["non_manifold"],
                    "ngons": o["ngons"],
                    "degenerate_faces": o["degenerate"],
                    "loose_vertices": o["loose_vertices"],
                },
            })
        return {
            "ok": True,
            "scope": [o["name"] for o in scope],
            "object_count": len(scope),
            "mesh_count": len(meshes),
            "vertex_count": sum(o["vertices"] for o in meshes),
            "edge_count": sum(o["triangles"] * 2 for o in meshes),
            "face_count": sum(o["triangles"] for o in meshes),
            "triangle_count": sum(o["triangles"] for o in meshes),
            "evaluated_triangle_count": sum(o["triangles"] for o in meshes),
            "material_count": len(mesh_materials),
            "materials": list(mesh_materials),
            "images": list(self.images),
            "image_count": len(self.images),
            "bounding_dimensions": [1.0, 1.0, 1.0],
            "bounds": {"min": [0, 0, 0], "max": [1, 1, 1]},
            "issues": {
                "missing_uvs": [o["name"] for o in meshes if not o["has_uvs"]],
                "unapplied_transforms": [o["name"] for o in meshes if not o["transforms_applied"]],
                "non_manifold": [o["name"] for o in meshes if o["non_manifold"]],
                "no_material": [o["name"] for o in meshes if not o["material"]],
            },
            "objects": per_object,
        }

    def _tool_validate_game_asset(self, objects=None, check_topology=True, **constraints) -> dict:
        analysis = self._tool_analyze_game_asset(objects=objects)
        if analysis.get("ok") is False:
            return analysis
        errors: list[dict] = []
        warnings: list[dict] = []
        issues = analysis["issues"]
        mesh_objects = [o for o in analysis["objects"] if o["type"] == "MESH"]
        if issues["unapplied_transforms"] and constraints.get("require_applied_transforms", True):
            errors.append({"rule": "require_applied_transforms",
                           "objects": issues["unapplied_transforms"],
                           "message": "Apply rotation and scale."})
        if issues["missing_uvs"] and constraints.get("require_uvs", True):
            errors.append({"rule": "require_uvs", "objects": issues["missing_uvs"],
                           "message": "UV map required."})
        if issues["no_material"] and constraints.get("require_materials", True):
            errors.append({"rule": "require_materials", "objects": issues["no_material"],
                           "message": "Material required."})
        if constraints.get("forbid_ngons", False):
            ngons = [o["name"] for o in mesh_objects if (o["topology"] or {}).get("ngons")]
            if ngons:
                errors.append({"rule": "forbid_ngons", "objects": ngons,
                               "message": "N-gons are not allowed."})
        if constraints.get("max_triangles") is not None and \
                analysis["evaluated_triangle_count"] > constraints["max_triangles"]:
            errors.append({"rule": "max_triangles", "limit": constraints["max_triangles"],
                           "actual": analysis["evaluated_triangle_count"],
                           "message": "Triangle budget exceeded."})
        if constraints.get("max_materials") is not None and \
                analysis["material_count"] > constraints["max_materials"]:
            errors.append({"rule": "max_materials", "limit": constraints["max_materials"],
                           "actual": analysis["material_count"],
                           "message": "Material budget exceeded."})
        degenerate = [o["name"] for o in mesh_objects if (o["topology"] or {}).get("degenerate_faces")]
        if degenerate:
            warnings.append({"rule": "degenerate_faces", "objects": degenerate,
                             "message": "Zero-area faces present."})
        loose = [o["name"] for o in mesh_objects if (o["topology"] or {}).get("loose_vertices")]
        if loose:
            warnings.append({"rule": "loose_vertices", "objects": loose,
                             "message": "Loose vertices present."})
        return {
            "ok": True, "passed": not errors, "error_count": len(errors),
            "warning_count": len(warnings), "errors": errors, "warnings": warnings,
            "constraints": dict(constraints), "summary": {
                "errors": len(errors), "warnings": len(warnings)},
        }

    def _export(self, tool: str, filename: str, objects=None, **params) -> dict:
        if isinstance(self.export_fail, str):
            raise RuntimeError(self.export_fail)
        if isinstance(self.export_fail, dict):
            return dict(self.export_fail)
        fmt = tool.split("_", 1)[1]
        exported = list(objects) if objects else []
        out = self.workspace / "exports" / f"{filename}.{fmt}"
        out.parent.mkdir(parents=True, exist_ok=True)
        if self.corrupt_export:
            out.write_bytes(b"NOT-A-VALID-MESH-FILE")
        elif fmt == "fbx":
            out.write_bytes(fbx_bytes())
        elif fmt == "glb":
            out.write_bytes(glb_bytes())
        else:
            if params.get("write_bin", True):
                (self.workspace / "exports" / f"{filename}.bin").write_bytes(b"\x00\x01\x02\x03")
            out.write_text(json.dumps({"asset": {"version": "2.0"}}), encoding="utf-8")
        for name in self.sidecar_images:
            source = Path(name)
            (self.workspace / "exports" / source.name).write_bytes(source.read_bytes())
        size = sum(p.stat().st_size for p in (self.workspace / "exports").glob(f"{filename}.*")
                   if p.suffix.lower() in (".fbx", ".glb", ".gltf", ".bin"))
        return {
            "ok": True, "path": str(out), "relative_path": f"exports/{out.name}",
            "file_size_bytes": size, "format": fmt.upper(), "object_count": len(exported),
            "objects": exported, "triangle_count": 12,
            "material_count": len(self.materials),
        }

    def _tool_export_fbx(self, filename="asset", objects=None, **params) -> dict:
        return self._export("export_fbx", filename, objects, **params)

    def _tool_export_glb(self, filename="asset", objects=None, **params) -> dict:
        return self._export("export_glb", filename, objects, **params)

    def _tool_export_gltf(self, filename="asset", objects=None, **params) -> dict:
        return self._export("export_gltf", filename, objects, **params)

    def _tool_apply_transforms(self, names=None, location=False, rotation=True,
                               scale=True, force_multi_user=False) -> dict:
        targets = set(names or [o["name"] for o in self.objects])
        changed = []
        for o in self.objects:
            if o["name"] in targets:
                o["transforms_applied"] = True
                o["negative_scale"] = False
                changed.append(o["name"])
        return {"ok": True, "objects": changed}

    def _tool_smart_uv_project(self, names=None, **params) -> dict:
        targets = set(names or [o["name"] for o in self.objects])
        changed = []
        for o in self.objects:
            if o["name"] in targets:
                o["has_uvs"] = True
                changed.append(o["name"])
        return {"ok": True, "objects": changed}

    def _tool_rename_object(self, name=None, new_name=None, **params) -> dict:
        for o in self.objects:
            if o["name"] == name:
                o["name"] = new_name
                return {"ok": True, "name": new_name}
        return {"ok": False, "error": f"No object named {name!r}", "error_type": "not_found"}


# ---------------------------------------------------------------------------
# Fake Unreal MCP gateway (transport-level)
# ---------------------------------------------------------------------------

def import_tool(name: str = "unreal_import_asset", arg: str = "request_path",
                arg_type: str = "string") -> dict:
    return {
        "name": name,
        "description": "Import an asset into the project from a pipeline request.",
        "inputSchema": {"type": "object", "properties": {arg: {"type": arg_type}}},
    }


def gateway_probe(tools: list[dict] | None = None, *, ok: bool = True,
                  error_type: str | None = None, error: str | None = None) -> dict:
    tools = list(tools or [])
    names = sorted(str(t.get("name")) for t in tools)
    return {
        "ok": ok, "error_type": error_type, "error": error,
        "tools": tools, "tool_names": names,
        "policy": "discovered" if ok else ("not_configured" if error_type == "not_configured" else "unavailable"),
    }


class FakeUnrealGateway:
    """Stand-in for the existing Unreal MCP gateway used by the orchestrator."""

    def __init__(self, probe: dict | None = None, *, on_call=None,
                 call_result: dict | None = None) -> None:
        self._probe = probe if probe is not None else gateway_probe([import_tool()])
        self.on_call = on_call
        self.call_result = call_result or {
            "ok": True, "result": {"content": [{"type": "text", "text": "accepted"}]}}
        self.probes = 0
        self.calls: list[tuple[str, dict]] = []

    def probe(self) -> dict:
        self.probes += 1
        return self._probe

    def call_tool(self, name: str, arguments: dict) -> dict:
        self.calls.append((name, dict(arguments)))
        if self.on_call is not None:
            return self.on_call(name, arguments)
        return self.call_result


# ---------------------------------------------------------------------------
# Simulated Unreal Python module for executing the generated import script
# ---------------------------------------------------------------------------

class _Props:
    """Mixin: editor properties live in a dict, plain attributes work too."""

    def __init__(self) -> None:
        self._props: dict = {}

    def set_editor_property(self, name, value):
        self._props[name] = value

    def get_editor_property(self, name, default=None):
        if name in self._props:
            return self._props[name]
        if default is not None:
            return default
        raise KeyError(name)


class _Class:
    def __init__(self, name: str) -> None:
        self._name = name

    def get_name(self) -> str:
        return self._name


class _Vector:
    def __init__(self, x=0.0, y=0.0, z=0.0) -> None:
        self.x, self.y, self.z = x, y, z

    def __sub__(self, other):
        return _Vector(self.x - other.x, self.y - other.y, self.z - other.z)


class _Bounds:
    def __init__(self) -> None:
        self.min = _Vector(0.0, 0.0, 0.0)
        self.max = _Vector(100.0, 100.0, 100.0)


class _GeomAgg:
    def __init__(self) -> None:
        self._props = {"convex_elems": [], "box_elems": []}

    def get_editor_property(self, name):
        return self._props[name]


class _BodySetup(_Props):
    def __init__(self) -> None:
        super().__init__()
        self._geom = _GeomAgg()
        self._props["agg_geom"] = self._geom


class _NaniteSettings(_Props):
    def __init__(self) -> None:
        super().__init__()
        self._props["enabled"] = False


class _Slot(_Props):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.material_slot_name = name
        self.material_interface = None


class _UnrealAsset(_Props):
    def __init__(self, name: str, path: str, class_name: str = "StaticMesh") -> None:
        super().__init__()
        self.name = name
        self.path = path
        self._class = _Class(class_name)
        self.saved = False
        self._props["static_materials"] = []
        self._props["materials"] = []
        self._props["nanite_settings"] = _NaniteSettings()
        self._props["body_setup"] = _BodySetup()
        self._props["lods"] = 1
        self._props["triangles"] = 12

    def get_class(self):
        return self._class

    def get_path_name(self) -> str:
        return f"{self.path}.{self.name}"

    def get_bounding_box(self):
        return _Bounds()

    def get_num_triangles(self, lod: int = 0) -> int:
        return int(self._props.get("triangles", 12))

    def set_material(self, index: int, material) -> None:
        slots = self._props["static_materials"]
        slots[index].material_interface = material

    def build(self) -> None:
        self.built = True

    # Texture-only helpers (harmless for other asset kinds).
    def blueprint_get_size_x(self) -> int:
        return 128

    def blueprint_get_size_y(self) -> int:
        return 128


class _FbxData(_Props):
    def __init__(self) -> None:
        super().__init__()


class _FbxImportUI(_Props):
    def __init__(self) -> None:
        super().__init__()
        self.static_mesh_import_data = _FbxData()
        self.skeletal_mesh_import_data = _FbxData()
        self._props["import_mesh"] = False
        self._props["import_as_skeletal"] = False
        self._props["import_materials"] = True
        self._props["import_textures"] = True
        self._props["import_animations"] = True

    def set_editor_property(self, name, value):
        self._props[name] = value


class _ImportTask(_Props):
    def __init__(self) -> None:
        super().__init__()
        self._objects: list = []

    def get_objects(self):
        return list(self._objects)


class _ReductionOptions(_Props):
    def __init__(self) -> None:
        super().__init__()
        self._props["reduction_settings"] = []


class _ReductionSettings(_Props):
    def __init__(self) -> None:
        super().__init__()
        self._props["percent_triangles"] = 1.0
        self._props["screen_size"] = 1.0


class _Subsystem:
    def __init__(self, module) -> None:
        self.module = module

    def set_lods(self, mesh, options) -> None:
        count = len(options.get_editor_property("reduction_settings"))
        mesh.set_editor_property("lods", max(1, count))

    def get_lod_count(self, mesh) -> int:
        return int(mesh.get_editor_property("lods"))

    def set_convex_decomposition_collisions(self, mesh, *args) -> None:
        body = mesh.get_editor_property("body_setup")
        geom = body.get_editor_property("agg_geom")
        geom.get_editor_property("convex_elems").append("hull")

    def set_nanite_settings(self, mesh, settings, apply_changes=False) -> None:
        mesh.set_editor_property("nanite_settings", settings)


class SimulatedUnrealModule(types.ModuleType):
    """A tiny, purely in-memory imitation of Unreal's ``unreal`` module."""

    def __init__(self) -> None:
        super().__init__("unreal")
        self.assets: dict[str, _UnrealAsset] = {}
        self.import_tasks: list[dict] = []
        self.fail_saves: set[str] = set()
        self.dirty_packages: dict = {}
        self.subsystem_error: str | None = None
        self.fail_import_suffixes: set[str] = set()
        self.fail_material_create = False
        self.subsystem = _Subsystem(self)

        self.imported_assets: list[_UnrealAsset] = []
        module = self

        class AssetImportTask(_ImportTask):
            pass

        class FbxImportUI(_FbxImportUI):
            pass

        class StaticMeshReductionOptions(_ReductionOptions):
            pass

        class StaticMeshReductionSettings(_ReductionSettings):
            pass

        class MeshNaniteSettings(_NaniteSettings):
            pass

        class _FBXImportType:
            FBXIT_STATIC_MESH = "FBXIT_STATIC_MESH"
            FBXIT_SKELETAL_MESH = "FBXIT_SKELETAL_MESH"

        class _Compression:
            TC_NORMALMAP = "TC_NORMALMAP"

        class StaticMesh(_UnrealAsset):
            def __init__(self):
                super().__init__("StaticMesh", "", "StaticMesh")

        class SkeletalMesh(_UnrealAsset):
            def __init__(self):
                super().__init__("SkeletalMesh", "", "SkeletalMesh")

        class Texture2D(_UnrealAsset):
            def __init__(self):
                super().__init__("Texture2D", "", "Texture2D")

        class MaterialInstanceConstant(_UnrealAsset):
            def __init__(self):
                super().__init__("MaterialInstanceConstant", "", "MaterialInstanceConstant")

        class MaterialInstanceConstantFactoryNew:
            pass

        class StaticMeshEditorSubsystem:
            pass

        class _AssetTools:
            def import_asset_tasks(self, tasks):
                for task in tasks:
                    filename = Path(task.get_editor_property("filename"))
                    dest_path = task.get_editor_property("destination_path")
                    dest_name = task.get_editor_property("destination_name")
                    options = task._props.get("options")
                    record = {
                        "filename": str(filename), "destination_path": dest_path,
                        "destination_name": dest_name,
                        "options": options,
                    }
                    module.import_tasks.append(record)
                    suffix = filename.suffix.lower()
                    if suffix in module.fail_import_suffixes:
                        continue
                    object_path = f"{dest_path}/{dest_name}"
                    if suffix in (".fbx", ".glb", ".gltf"):
                        skeletal = bool(
                            isinstance(options, _FbxImportUI)
                            and options.get_editor_property("import_as_skeletal"))
                        asset = _UnrealAsset(
                            dest_name, object_path,
                            "SkeletalMesh" if skeletal else "StaticMesh")
                        slot = _Slot("M_wood")
                        asset._props["static_materials"] = [slot]
                        asset._props["materials"] = [slot]
                        if options is not None and hasattr(options, "static_mesh_import_data"):
                            pass
                    else:
                        asset = _UnrealAsset(dest_name, object_path, "Texture2D")
                    module.assets[object_path] = asset
                    module.imported_assets.append(asset)
                    object_holder = getattr(task, "_objects", None)
                    if object_holder is not None:
                        object_holder.append(asset)

            def create_asset(self, asset_name, package_path, asset_class, factory):
                if module.fail_material_create:
                    raise RuntimeError("simulated create_asset failure")
                object_path = f"{package_path}/{asset_name}"
                asset = _UnrealAsset(asset_name, object_path, "MaterialInstanceConstant")
                module.assets[object_path] = asset
                return asset

        class AssetToolsHelpers:
            @staticmethod
            def get_asset_tools():
                return _AssetTools()

        class EditorAssetLibrary:
            @staticmethod
            def list_assets(folder, recursive=True, include_folder=False):
                prefix = folder.rstrip("/") + "/"
                return sorted(p for p in module.assets if p.startswith(prefix))

            @staticmethod
            def save_asset(path, only_if_is_dirty=False):
                if path in module.fail_saves or path not in module.assets:
                    return False
                module.assets[path].saved = True
                return True

        class EditorLoadingAndSavingUtils:
            @staticmethod
            def get_dirty_content_packages():
                return dict(module.dirty_packages)

        class _ClassRef:
            pass

        self.AssetImportTask = AssetImportTask
        self.FbxImportUI = FbxImportUI
        self.FBXImportType = _FBXImportType
        self.StaticMeshReductionOptions = StaticMeshReductionOptions
        self.StaticMeshReductionSettings = StaticMeshReductionSettings
        self.MeshNaniteSettings = MeshNaniteSettings
        self.TextureCompressionSettings = _Compression
        self.StaticMesh = StaticMesh
        self.SkeletalMesh = SkeletalMesh
        self.Texture2D = Texture2D
        self.MaterialInstanceConstant = MaterialInstanceConstant
        self.MaterialInstanceConstantFactoryNew = MaterialInstanceConstantFactoryNew
        self.StaticMeshEditorSubsystem = StaticMeshEditorSubsystem
        self.AssetToolsHelpers = AssetToolsHelpers
        self.EditorAssetLibrary = EditorAssetLibrary
        self.EditorLoadingAndSavingUtils = EditorLoadingAndSavingUtils

    # Module-level functions used by the generated script.
    def load_asset(self, object_path):
        return self.assets.get(str(object_path).split(".")[0])

    def get_editor_subsystem(self, cls):
        if self.subsystem_error:
            raise RuntimeError(self.subsystem_error)
        return self.subsystem


def make_import_report(
    manifest: dict,
    request: dict,
    *,
    status: str = "verified",
    issues: list[dict] | None = None,
    mesh_overrides: dict | None = None,
    textures: list[dict] | None = None,
    materials: list[dict] | None = None,
    saved_assets: list[str] | None = None,
    save_failures: list[str] | None = None,
) -> dict:
    """Build a realistic verification report matching a manifest + request."""
    mesh = {
        "imported": True,
        "resolved_object_path": request["mesh"]["object_path"],
        "triangles_lod0": 12,
        "lods": request["lods"]["count"],
        "collision": {
            "total": 1 if request["collision"]["expected"] else 0,
            "convex": 1 if request["collision"]["expected"] else 0,
            "box": 0,
        },
        "material_slots": [m["name"] for m in request["materials"]],
    }
    mesh.update(mesh_overrides or {})
    default_textures = [
        {"name": t["name"], "imported": True, "object_path": t["object_path"]}
        for t in request["textures"]
    ]
    default_materials = [
        {
            "name": m["name"],
            "object_path": m["object_path"],
            "instance_created": bool(m["parent_material"]),
            "assigned_slots": [m["name"]] if m["parent_material"] else [],
        }
        for m in request["materials"]
    ]
    report = {
        "schema": "blender_asset_unreal_import_report/1",
        "generated_by": "test",
        "executed_at": "2026-01-01T00:00:00Z",
        "status": status,
        "asset_name": manifest["asset_name"],
        "fingerprint": manifest["fingerprint"],
        "request_path": "test",
        "issues": list(issues or []),
        "mesh": mesh,
        "textures": default_textures if textures is None else textures,
        "materials": default_materials if materials is None else materials,
        "saved_assets": (
            [request["mesh"]["object_path"]]
            + [t["object_path"] for t in request["textures"]]
            if saved_assets is None else saved_assets
        ),
        "save_failures": list(save_failures or []),
    }
    return report


def load_generated_script(script_path: Path) -> dict:
    """Execute a generated Unreal import script as a module namespace.

    The script imports ``unreal`` lazily inside ``main``, so executing its
    top-level code needs no Unreal installation.
    """
    source = Path(script_path).read_text(encoding="utf-8")
    namespace = {"__name__": "generated_unreal_import_script",
                 "__file__": str(script_path)}
    exec(compile(source, str(script_path), "exec"), namespace)  # noqa: S102 - test fixture
    return namespace


def run_generated_script(script_path: Path, unreal_module: SimulatedUnrealModule,
                         argv: list[str] | None = None) -> int:
    """Run the generated script's ``main`` against a simulated ``unreal`` module."""
    namespace = load_generated_script(script_path)
    previous = sys.modules.get("unreal")
    sys.modules["unreal"] = unreal_module
    try:
        return int(namespace["main"]([str(script_path), *(argv or [])]))
    finally:
        if previous is None:
            sys.modules.pop("unreal", None)
        else:
            sys.modules["unreal"] = previous
