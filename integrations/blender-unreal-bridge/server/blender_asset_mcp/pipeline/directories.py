"""Asset library directory conventions.

Layout under the configured library root::

    <library_root>/
      Assets/
        Environment/<asset_name>/{Materials,Textures,Meshes,Exports,Manifests,Validation}
        Characters/<asset_name>/{...}
        Props/<asset_name>/{...}
      Logs/pipeline.jsonl

Every asset keeps its own copy of the six canonical folders, so the layout
``Assets/{Environment,Characters,Props}/{Materials,Textures,Meshes,Exports,Manifests,Validation}``
is always predictable regardless of which asset type is addressed.

All names are validated before a path is formed; a manifest can never point
outside the library root.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

CATEGORY_BY_TYPE = {
    "environment": "Environment",
    "character": "Characters",
    "prop": "Props",
}
TYPE_ALIASES = {
    "environment": "environment",
    "environments": "environment",
    "level": "environment",
    "characters": "character",
    "character": "character",
    "skeletal": "character",
    "props": "prop",
    "prop": "prop",
    "static_mesh": "prop",
}
CATEGORIES = ("Environment", "Characters", "Props")
ASSET_SUBDIRS = ("Materials", "Textures", "Meshes", "Exports", "Manifests", "Validation")

ASSET_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_SAFE_FILE_RE = re.compile(r"[^A-Za-z0-9._-]+")
_FORBIDDEN_FILENAME_CHARS = set('<>:"|?*\\/')


class LibraryError(ValueError):
    """An asset name, type or path that violates the library rules."""


def normalize_asset_type(value: str) -> str:
    key = (value or "").strip().lower()
    try:
        return TYPE_ALIASES[key]
    except KeyError as exc:
        raise LibraryError(
            f"Unknown asset_type {value!r}. Use 'environment', 'character' "
            "or 'prop'.") from exc


def category_for(asset_type: str) -> str:
    return CATEGORY_BY_TYPE[normalize_asset_type(asset_type)]


def validate_asset_name(value: str) -> str:
    """Asset names are lowercase snake_case, 2..64 characters."""
    name = (value or "").strip()
    if not ASSET_NAME_RE.fullmatch(name):
        raise LibraryError(
            f"Invalid asset_name {value!r}: use lowercase letters, digits and "
            "underscores, starting with a letter (2-64 characters).")
    return name


def sanitize_filename(value: str, fallback: str = "file") -> str:
    """Turn a Blender image/material name into a safe single filename stem."""
    raw = (value or "").strip().replace("\\", "/").split("/")[-1]
    cleaned = _SAFE_FILE_RE.sub("_", raw).strip("._")
    cleaned = re.sub(r"_+", "_", cleaned)
    return cleaned or fallback


def ensure_within(root: Path, candidate: Path) -> Path:
    """Resolve *candidate* and refuse anything that escapes *root*."""
    root_resolved = Path(root).resolve()
    candidate_resolved = Path(candidate).resolve()
    if candidate_resolved != root_resolved and root_resolved not in candidate_resolved.parents:
        raise LibraryError(
            f"Path {candidate} escapes the library root {root_resolved}.")
    return candidate_resolved


@dataclass(frozen=True)
class AssetPaths:
    """Resolved directories for one asset."""

    library_root: Path
    category: str
    asset_name: str
    asset_type: str

    @property
    def assets_root(self) -> Path:
        return self.library_root / "Assets"

    @property
    def category_dir(self) -> Path:
        return self.assets_root / self.category

    @property
    def root(self) -> Path:
        return self.category_dir / self.asset_name

    @property
    def materials(self) -> Path:
        return self.root / "Materials"

    @property
    def textures(self) -> Path:
        return self.root / "Textures"

    @property
    def meshes(self) -> Path:
        return self.root / "Meshes"

    @property
    def exports(self) -> Path:
        return self.root / "Exports"

    @property
    def manifests(self) -> Path:
        return self.root / "Manifests"

    @property
    def validation(self) -> Path:
        return self.root / "Validation"

    def all_dirs(self) -> dict[str, Path]:
        return {
            "root": self.root,
            "Materials": self.materials,
            "Textures": self.textures,
            "Meshes": self.meshes,
            "Exports": self.exports,
            "Manifests": self.manifests,
            "Validation": self.validation,
        }

    def ensure(self) -> "AssetPaths":
        for directory in self.all_dirs().values():
            directory.mkdir(parents=True, exist_ok=True)
        return self

    @property
    def manifest_path(self) -> Path:
        return self.manifests / f"{self.asset_name}.manifest.json"

    @property
    def import_request_path(self) -> Path:
        return self.manifests / f"{self.asset_name}.unreal_import.json"

    @property
    def import_script_path(self) -> Path:
        return self.manifests / f"{self.asset_name}.unreal_import.py"

    @property
    def import_report_path(self) -> Path:
        return self.manifests / f"{self.asset_name}.unreal_report.json"

    def validation_report_path(self, kind: str = "blender") -> Path:
        safe_kind = sanitize_filename(kind, "blender").lower()
        return self.validation / f"{self.asset_name}.{safe_kind}_validation.json"

    def relative(self, path: Path) -> str:
        """Path relative to the asset root, always with forward slashes."""
        resolved = ensure_within(self.root, path)
        return resolved.relative_to(self.root.resolve()).as_posix()

    def absolute(self, relative_path: str) -> Path:
        """Resolve a manifest-relative path, refusing traversal."""
        rel = (relative_path or "").replace("\\", "/").strip()
        if not rel or rel.startswith("/") or ".." in rel.split("/"):
            raise LibraryError(f"Unsafe relative path in manifest: {relative_path!r}")
        if len(rel) > 1 and rel[1] == ":":
            raise LibraryError(f"Absolute path in manifest: {relative_path!r}")
        return ensure_within(self.root, self.root / rel)


class AssetLibrary:
    """Access to the configured asset library root."""

    def __init__(self, library_root: Path | str):
        self.root = Path(library_root).expanduser().resolve()

    @property
    def assets_root(self) -> Path:
        return self.root / "Assets"

    def ensure_layout(self) -> Path:
        for category in CATEGORIES:
            (self.assets_root / category).mkdir(parents=True, exist_ok=True)
        (self.root / "Logs").mkdir(parents=True, exist_ok=True)
        return self.assets_root

    def paths(self, asset_name: str, asset_type: str) -> AssetPaths:
        name = validate_asset_name(asset_name)
        normalized_type = normalize_asset_type(asset_type)
        return AssetPaths(
            library_root=self.root,
            category=CATEGORY_BY_TYPE[normalized_type],
            asset_name=name,
            asset_type=normalized_type,
        )

    def asset_dir(self, category_dir_name: str, asset_name: str) -> AssetPaths | None:
        """Locate an existing asset from its on-disk category folder name."""
        if category_dir_name not in CATEGORIES:
            raise LibraryError(f"Unknown category folder: {category_dir_name!r}")
        if not ASSET_NAME_RE.fullmatch(asset_name or ""):
            raise LibraryError(f"Invalid asset_name: {asset_name!r}")
        type_by_category = {
            "Environment": "environment",
            "Characters": "character",
            "Props": "prop",
        }
        library_root = self.root
        return AssetPaths(
            library_root=library_root,
            category=category_dir_name,
            asset_name=asset_name,
            asset_type=type_by_category[category_dir_name],
        )

    def find_asset(
        self, asset_name: str, asset_type: str | None = None
    ) -> AssetPaths | None:
        """Find the asset directory, optionally constraining the category."""
        validate_asset_name(asset_name)
        categories = [category_for(asset_type)] if asset_type else list(CATEGORIES)
        for category in categories:
            candidate = self.asset_dir(category, asset_name)
            if candidate is not None and candidate.manifest_path.is_file():
                return candidate
        if asset_type:
            candidate = self.paths(asset_name, asset_type)
            if candidate.root.is_dir():
                return candidate
        return None

    def list_assets(self, category: str | None = None) -> list[dict]:
        """List asset directories that contain a manifest."""
        categories = [category] if category else list(CATEGORIES)
        results = []
        for category_name in categories:
            if category_name not in CATEGORIES:
                raise LibraryError(f"Unknown category: {category_name!r}")
            base = self.assets_root / category_name
            if not base.is_dir():
                continue
            for child in sorted(base.iterdir()):
                manifest = child / "Manifests" / f"{child.name}.manifest.json"
                if child.is_dir() and manifest.is_file():
                    results.append({
                        "asset_name": child.name,
                        "category": category_name,
                        "asset_dir": str(child),
                        "manifest_path": str(manifest),
                    })
        return results
