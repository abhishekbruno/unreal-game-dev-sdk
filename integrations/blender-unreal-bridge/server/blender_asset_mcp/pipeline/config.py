"""Pipeline configuration.

Everything is configurable and nothing is hardcoded to an absolute path.

Resolution order (later wins):

1. built-in defaults derived from the existing workspace rules
   (``BLENDER_MCP_WORKSPACE`` / ``~/blender-asset-mcp/workspace``)
2. an optional JSON config file: ``$BLENDER_ASSET_PIPELINE_CONFIG`` or
   ``<workspace>/pipeline_config.json``
3. environment variables

Config file keys (all optional)::

    {
      "library_root": "library",
      "unreal_content_root": "/Game/GeneratedAssets",
      "default_profile": "standard",
      "max_retries": 2,
      "export_timeout_s": 240,
      "unreal": {
        "command": null,
        "args": [],
        "timeout_s": 60
      }
    }

Environment variables::

    BLENDER_ASSET_LIBRARY            library root (default <workspace>/library)
    BLENDER_ASSET_UNREAL_CONTENT_ROOT  Unreal content root, must start with /Game/
    BLENDER_ASSET_DEFAULT_PROFILE    prototype | standard | high | cinematic
    BLENDER_ASSET_MAX_RETRIES        bounded feedback retries (0..5)
    BLENDER_ASSET_EXPORT_TIMEOUT     export timeout in seconds
    BLENDER_ASSET_UNREAL_MCP_COMMAND optional existing Unreal MCP command
    BLENDER_ASSET_UNREAL_MCP_ARGS    optional JSON array of arguments
    BLENDER_ASSET_UNREAL_MCP_TIMEOUT optional Unreal MCP timeout in seconds
    BLENDER_ASSET_PIPELINE_CONFIG    optional path to a JSON config file
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from .. import paths as mcp_paths

ENV_LIBRARY = "BLENDER_ASSET_LIBRARY"
ENV_CONTENT_ROOT = "BLENDER_ASSET_UNREAL_CONTENT_ROOT"
ENV_DEFAULT_PROFILE = "BLENDER_ASSET_DEFAULT_PROFILE"
ENV_MAX_RETRIES = "BLENDER_ASSET_MAX_RETRIES"
ENV_EXPORT_TIMEOUT = "BLENDER_ASSET_EXPORT_TIMEOUT"
ENV_UNREAL_COMMAND = "BLENDER_ASSET_UNREAL_MCP_COMMAND"
ENV_UNREAL_ARGS = "BLENDER_ASSET_UNREAL_MCP_ARGS"
ENV_UNREAL_TIMEOUT = "BLENDER_ASSET_UNREAL_MCP_TIMEOUT"
ENV_CONFIG_FILE = "BLENDER_ASSET_PIPELINE_CONFIG"

CONFIG_FILENAME = "pipeline_config.json"

MAX_RETRIES_HARD_CAP = 5
_PROFILE_NAMES = ("prototype", "standard", "high", "cinematic")
_CONTENT_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_\-]*$")


class ConfigError(ValueError):
    """Invalid pipeline configuration."""


@dataclass(frozen=True)
class UnrealGatewayConfig:
    """How to reach the *existing* Unreal MCP server, if configured.

    The pipeline never starts, installs or replaces an Unreal MCP. When the
    command is unset the pipeline simply reports that the live gateway is not
    configured and still produces operator-ready import artifacts.
    """

    command: str | None = None
    args: tuple[str, ...] = ()
    timeout_s: float = 60.0

    @property
    def configured(self) -> bool:
        return bool(self.command)

    def to_dict(self) -> dict:
        return {
            "command": self.command,
            "args": list(self.args),
            "timeout_s": self.timeout_s,
            "configured": self.configured,
        }


def validate_content_root(value: str) -> str:
    """Validate an Unreal content root such as ``/Game/GeneratedAssets``."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigError("unreal_content_root must be a non-empty string.")
    root = value.strip()
    if "\\" in root or " " in root:
        raise ConfigError(
            "unreal_content_root must not contain backslashes or spaces.")
    if not root.startswith("/Game/") or root == "/Game/":
        raise ConfigError(
            "unreal_content_root must start with '/Game/' and name a folder.")
    segments = root.strip("/").split("/")
    for segment in segments:
        if not _CONTENT_SEGMENT_RE.fullmatch(segment):
            raise ConfigError(
                f"unreal_content_root contains an unsafe path segment: "
                f"{segment!r}")
    return "/" + "/".join(segments)


def _positive_float(value, field_name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{field_name} must be a number, got {value!r}.") from exc
    if number <= 0:
        raise ConfigError(f"{field_name} must be greater than zero.")
    return number


def _retries(value, field_name: str) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{field_name} must be an integer, got {value!r}.") from exc
    if isinstance(value, bool):
        raise ConfigError(f"{field_name} must be an integer, got a boolean.")
    if number < 0 or number > MAX_RETRIES_HARD_CAP:
        raise ConfigError(
            f"{field_name} must be between 0 and {MAX_RETRIES_HARD_CAP}.")
    return number


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ConfigError(f"Could not read config file {path}: {exc}") from exc
    except ValueError as exc:
        raise ConfigError(f"Config file {path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"Config file {path} must contain a JSON object.")
    return data


def _resolve_path(value: str | os.PathLike, base: Path) -> Path:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate.resolve()


def _parse_args(raw, field_name: str) -> tuple[str, ...]:
    if raw is None:
        return ()
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError as exc:
            raise ConfigError(f"{field_name} must be a JSON array of strings.") from exc
    if not isinstance(raw, (list, tuple)) or not all(isinstance(a, str) for a in raw):
        raise ConfigError(f"{field_name} must be a list of strings.")
    return tuple(raw)


@dataclass(frozen=True)
class PipelineConfig:
    """Resolved pipeline configuration (immutable)."""

    workspace_root: Path
    library_root: Path
    unreal_content_root: str = "/Game/GeneratedAssets"
    default_profile: str = "standard"
    max_retries: int = 2
    export_timeout_s: float = 240.0
    unreal: UnrealGatewayConfig = field(default_factory=UnrealGatewayConfig)

    # -- derived locations -------------------------------------------------
    @property
    def assets_root(self) -> Path:
        return self.library_root / "Assets"

    @property
    def log_root(self) -> Path:
        return self.library_root / "Logs"

    @property
    def log_file(self) -> Path:
        return self.log_root / "pipeline.jsonl"

    # -- construction ------------------------------------------------------
    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "PipelineConfig":
        env = os.environ if env is None else env
        workspace = _resolve_path(
            env.get("BLENDER_MCP_WORKSPACE", "").strip()
            or (Path.home() / "blender-asset-mcp" / "workspace"),
            Path.cwd(),
        )

        data: dict = {}
        config_path_raw = env.get(ENV_CONFIG_FILE, "").strip()
        if config_path_raw:
            config_path = _resolve_path(config_path_raw, workspace)
            if not config_path.is_file():
                raise ConfigError(
                    f"{ENV_CONFIG_FILE} points to a missing file: {config_path}")
            data = _read_json(config_path)
        else:
            default_file = workspace / CONFIG_FILENAME
            if default_file.is_file():
                data = _read_json(default_file)

        base_dir = workspace
        if "library_root" in data:
            library_root = _resolve_path(str(data["library_root"]), base_dir)
        else:
            library_root = (workspace / "library").resolve()
        env_library = env.get(ENV_LIBRARY, "").strip()
        if env_library:
            library_root = _resolve_path(env_library, workspace)

        content_root = validate_content_root(
            str(data.get("unreal_content_root", "/Game/GeneratedAssets")))
        env_content = env.get(ENV_CONTENT_ROOT, "").strip()
        if env_content:
            content_root = validate_content_root(env_content)

        default_profile = str(data.get("default_profile", "standard")).strip().lower()
        env_profile = env.get(ENV_DEFAULT_PROFILE, "").strip().lower()
        if env_profile:
            default_profile = env_profile
        if default_profile not in _PROFILE_NAMES:
            raise ConfigError(
                f"default_profile must be one of {list(_PROFILE_NAMES)}, "
                f"got {default_profile!r}.")

        max_retries = _retries(data.get("max_retries", 2), "max_retries")
        env_retries = env.get(ENV_MAX_RETRIES, "").strip()
        if env_retries:
            max_retries = _retries(env_retries, ENV_MAX_RETRIES)

        export_timeout = _positive_float(
            data.get("export_timeout_s", 240.0), "export_timeout_s")
        env_timeout = env.get(ENV_EXPORT_TIMEOUT, "").strip()
        if env_timeout:
            export_timeout = _positive_float(env_timeout, ENV_EXPORT_TIMEOUT)

        unreal_data = data.get("unreal") or {}
        if not isinstance(unreal_data, dict):
            raise ConfigError("'unreal' in the config file must be an object.")
        unreal_command = unreal_data.get("command")
        if unreal_command is not None and not isinstance(unreal_command, str):
            raise ConfigError("'unreal.command' must be a string or null.")
        unreal_args = _parse_args(unreal_data.get("args"), "unreal.args")
        unreal_timeout = _positive_float(
            unreal_data.get("timeout_s", 60.0), "unreal.timeout_s")

        env_command = env.get(ENV_UNREAL_COMMAND, "").strip()
        if env_command:
            unreal_command = env_command
        env_args = env.get(ENV_UNREAL_ARGS, "").strip()
        if env_args:
            unreal_args = _parse_args(env_args, ENV_UNREAL_ARGS)
        env_unreal_timeout = env.get(ENV_UNREAL_TIMEOUT, "").strip()
        if env_unreal_timeout:
            unreal_timeout = _positive_float(env_unreal_timeout, ENV_UNREAL_TIMEOUT)

        unreal = UnrealGatewayConfig(
            command=unreal_command.strip() if isinstance(unreal_command, str) and unreal_command.strip() else None,
            args=unreal_args,
            timeout_s=unreal_timeout,
        )

        return cls(
            workspace_root=workspace,
            library_root=library_root,
            unreal_content_root=content_root,
            default_profile=default_profile,
            max_retries=max_retries,
            export_timeout_s=export_timeout,
            unreal=unreal,
        )

    def with_overrides(self, **changes) -> "PipelineConfig":
        """Return a copy with selected fields replaced (validated)."""
        from dataclasses import replace

        if "unreal_content_root" in changes:
            changes["unreal_content_root"] = validate_content_root(
                changes["unreal_content_root"])
        if "default_profile" in changes:
            value = str(changes["default_profile"]).strip().lower()
            if value not in _PROFILE_NAMES:
                raise ConfigError(
                    f"default_profile must be one of {list(_PROFILE_NAMES)}.")
            changes["default_profile"] = value
        if "max_retries" in changes:
            changes["max_retries"] = _retries(changes["max_retries"], "max_retries")
        if "export_timeout_s" in changes:
            changes["export_timeout_s"] = _positive_float(
                changes["export_timeout_s"], "export_timeout_s")
        return replace(self, **changes)

    def to_dict(self) -> dict:
        return {
            "workspace_root": str(self.workspace_root),
            "library_root": str(self.library_root),
            "assets_root": str(self.assets_root),
            "log_root": str(self.log_root),
            "unreal_content_root": self.unreal_content_root,
            "default_profile": self.default_profile,
            "max_retries": self.max_retries,
            "export_timeout_s": self.export_timeout_s,
            "unreal": self.unreal.to_dict(),
        }


def default_config() -> PipelineConfig:
    """Shortcut used by the MCP tool layer."""
    return PipelineConfig.from_env()
