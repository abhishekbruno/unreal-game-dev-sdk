"""Quality profiles for Blender-side validation and export.

A profile is a small immutable budget/requirements bundle. It is deliberately
separate from validation logic: validators consume profiles, they do not
hardcode numbers. The four profiles follow the brief: Prototype, Standard,
High Quality and Cinematic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

PROFILE_NAMES = ("prototype", "standard", "high", "cinematic")

_NANITE_RENDERING_APIS = frozenset({
    "dx12", "d3d12", "vulkan", "vulkan_sm6", "metal", "sm6", "sm5",
})


class ProfileError(ValueError):
    """Unknown profile name."""


@dataclass(frozen=True)
class QualityProfile:
    name: str
    display_name: str
    description: str
    max_triangles: int
    max_vertices: int
    max_materials: int
    max_texture_size: int
    max_lods: int
    require_uvs: bool = True
    require_applied_transforms: bool = True
    require_materials: bool = True
    forbid_ngons: bool = True
    forbid_non_manifold: bool = False
    require_collision: bool = False
    allow_nanite: bool = False

    def blender_constraints(self) -> dict:
        """Constraints passed to the existing ``validate_game_asset`` tool."""
        return {
            "max_triangles": self.max_triangles,
            "max_vertices": self.max_vertices,
            "max_materials": self.max_materials,
            "require_uvs": self.require_uvs,
            "require_applied_transforms": self.require_applied_transforms,
            "require_materials": self.require_materials,
            "forbid_ngons": self.forbid_ngons,
            "forbid_non_manifold": self.forbid_non_manifold,
        }

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "max_triangles": self.max_triangles,
            "max_vertices": self.max_vertices,
            "max_materials": self.max_materials,
            "max_texture_size": self.max_texture_size,
            "max_lods": self.max_lods,
            "require_uvs": self.require_uvs,
            "require_applied_transforms": self.require_applied_transforms,
            "require_materials": self.require_materials,
            "forbid_ngons": self.forbid_ngons,
            "forbid_non_manifold": self.forbid_non_manifold,
            "require_collision": self.require_collision,
            "allow_nanite": self.allow_nanite,
        }


PROFILES: Mapping[str, QualityProfile] = {
    "prototype": QualityProfile(
        name="prototype",
        display_name="Prototype",
        description="Fast block-out asset for greyboxing; minimal budgets and no collision requirement.",
        max_triangles=5_000,
        max_vertices=8_000,
        max_materials=2,
        max_texture_size=1024,
        max_lods=1,
        forbid_ngons=False,
        require_collision=False,
        allow_nanite=False,
    ),
    "standard": QualityProfile(
        name="standard",
        display_name="Standard",
        description="Default shipping-quality prop/environment budget; UVs, transforms, materials, no n-gons and collision.",
        max_triangles=25_000,
        max_vertices=40_000,
        max_materials=3,
        max_texture_size=2048,
        max_lods=3,
        forbid_ngons=True,
        require_collision=True,
        allow_nanite=False,
    ),
    "high": QualityProfile(
        name="high",
        display_name="High Quality",
        description="Hero asset budget allowing denser geometry, 4K textures, 4 LODs and opt-in Nanite on eligible static meshes.",
        max_triangles=100_000,
        max_vertices=160_000,
        max_materials=4,
        max_texture_size=4096,
        max_lods=4,
        forbid_ngons=True,
        require_collision=True,
        allow_nanite=True,
    ),
    "cinematic": QualityProfile(
        name="cinematic",
        display_name="Cinematic",
        description="Offline/cinematic budget: high geometry and 8K textures; Nanite allowed only when explicitly requested.",
        max_triangles=500_000,
        max_vertices=800_000,
        max_materials=8,
        max_texture_size=8192,
        max_lods=5,
        forbid_ngons=False,
        require_collision=True,
        allow_nanite=True,
    ),
}


def get_profile(name: str | None) -> QualityProfile:
    """Resolve a profile by name (case-insensitive)."""
    key = (name or "standard").strip().lower()
    try:
        return PROFILES[key]
    except KeyError as exc:
        raise ProfileError(
            f"Unknown quality profile {name!r}. Valid profiles: "
            f"{', '.join(PROFILE_NAMES)}.") from exc


def list_profiles() -> list[dict]:
    return [profile.to_dict() for profile in PROFILES.values()]


def parse_engine_major(ue_version: str | None) -> int | None:
    """Return the major version from strings like ``5.8.4`` or ``5``."""
    if not ue_version:
        return None
    head = str(ue_version).strip().split(".", 1)[0]
    try:
        return int(head)
    except ValueError:
        return None


def nanite_eligibility(
    asset_type: str,
    profile: QualityProfile,
    *,
    ue_version: str | None = None,
    rendering_api: str | None = None,
) -> tuple[bool, str]:
    """Decide whether Nanite may be *enabled* for this asset.

    Nanite is optional and never enabled automatically. This function answers
    "could it be enabled" and explains why not when the answer is no.

    * only static meshes (characters/skeletal meshes are not eligible here)
    * only profiles that explicitly allow it (high, cinematic)
    * only UE 5+ when the version is supplied
    * only on rendering APIs that support Nanite when one is supplied
    """
    if asset_type == "character":
        return False, "skeletal/character meshes are not Nanite-eligible in this pipeline"
    if not profile.allow_nanite:
        return False, f"profile '{profile.name}' does not allow Nanite"
    major = parse_engine_major(ue_version)
    if ue_version is not None and major is None:
        return False, f"unrecognised Unreal version: {ue_version!r}"
    if major is not None and major < 5:
        return False, f"Nanite requires Unreal Engine 5 or newer (got {ue_version})"
    if rendering_api is not None:
        normalized = rendering_api.strip().lower().replace("-", "").replace("_", "")
        if normalized not in _NANITE_RENDERING_APIS:
            return False, f"rendering API {rendering_api!r} does not support Nanite"
    return True, "eligible; Nanite is enabled only when explicitly requested"
