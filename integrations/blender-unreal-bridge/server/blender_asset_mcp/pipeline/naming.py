"""Naming and naming-convention checks.

Conventions (industry/Unreal standard, re-implemented clean-room):

* textures: ``T_<name>[_<role>]`` with role suffixes such as ``_BaseColor``,
  ``_Normal``, ``_Roughness``, ``_Metallic``, ``_AO``, ``_Height``,
  ``_Emissive`` or shorthand ``_D``/``_N``/``_R``/``_M``/``_ORM``
* materials: ``M_<name>`` or ``MI_<name>``
* static meshes: ``SM_<name>``; skeletal meshes: ``SK_<name>``
* collision: ``UCX_<mesh>_NN`` (convex), ``UBX_`` (box), ``UCP_`` (capsule),
  ``USP_`` (sphere), ``UBS_`` (convex-blocking)
* LODs: ``<base>_LOD<n>``
* asset names in this pipeline are lowercase snake_case.
"""

from __future__ import annotations

import re

from .profiles import QualityProfile
from .rules import RuleResult

TEXTURE_PREFIX = "T_"
MATERIAL_PREFIXES = ("M_", "MI_")
STATIC_MESH_PREFIX = "SM_"
SKELETAL_MESH_PREFIX = "SK_"
COLLISION_PREFIXES = ("UCX_", "UBX_", "UCP_", "USP_", "UBS_")

LOD_RE = re.compile(r"_LOD(\d+)$")
COLLISION_LOD_RE = re.compile(r"^(UCX|UBX|UCP|USP|UBS)_(.*?)(?:_LOD\d+)?(?:_\d{2})?$")

# Checked in order; each entry is (role, full-suffix matches, exact tokens).
# Suffix matches are tested against the final underscore/hyphen/space token so
# names like "T_Wood_BaseColor" and "woodbasecolor" both classify, while
# "T_Wood_ColorChart" does not accidentally read as base color.
_ROLE_RULES: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("orm", ("orm", "occlusionroughnessmetallic"), ("orm",)),
    ("basecolor", ("basecolor", "albedo", "diffuse", "color", "colour"),
     ("d", "diff", "bc", "col", "color", "colour", "albedo", "diffuse", "basecolor")),
    ("normal", ("normal", "normalmap", "nrm"), ("n", "nor", "nrm", "normal", "normalmap")),
    ("roughness", ("roughness", "rough"), ("r", "rough", "roughness")),
    ("metallic", ("metallic", "metalness", "metal"), ("m", "metal", "metallic", "metalness")),
    ("ao", ("ambientocclusion", "occlusion", "ao"), ("ao", "occlusion")),
    ("height", ("height", "displacement", "disp"), ("h", "height", "displacement", "disp")),
    ("emissive", ("emissive", "emission"), ("e", "emissive", "emission")),
    ("opacity", ("opacity", "alpha"), ("op", "opacity", "alpha")),
)


def classify_texture_role(name: str) -> str:
    """Best-effort PBR role for a texture name; ``unknown`` when unsure.

    This is a naming heuristic only, not a guarantee about pixel content.
    """
    stem = (name or "").strip().lower()
    if "." in stem:
        stem = stem.rsplit(".", 1)[0]
    tokens = [t for t in re.split(r"[_\-.\s]+", stem) if t]
    if not tokens:
        return "unknown"
    last = tokens[-1]
    for role, suffixes, exact in _ROLE_RULES:
        if last in exact:
            return role
        for suffix in suffixes:
            if last.endswith(suffix):
                return role
    # Fall back to scanning all tokens (handles "wood_diff_2k" style names).
    for role, _suffixes, exact in _ROLE_RULES:
        if any(token in exact for token in tokens):
            return role
    return "unknown"


def is_collision_name(name: str) -> bool:
    return (name or "").startswith(COLLISION_PREFIXES)


def lod_level(name: str) -> int | None:
    match = LOD_RE.search(name or "")
    return int(match.group(1)) if match else None


def unreal_mesh_name(asset_name: str, asset_type: str) -> str:
    """Unreal object name for the imported mesh."""
    if asset_type == "character":
        return f"{SKELETAL_MESH_PREFIX}{asset_name}"
    return f"{STATIC_MESH_PREFIX}{asset_name}"


def suggested_texture_name(source_name: str, role: str, asset_name: str | None = None) -> str:
    """Suggested ``T_`` name for a texture currently named *source_name*."""
    stem = (source_name or "").rsplit(".", 1)[0]
    if stem.startswith(TEXTURE_PREFIX):
        return stem
    suffix = {
        "basecolor": "BaseColor",
        "normal": "Normal",
        "roughness": "Roughness",
        "metallic": "Metallic",
        "ao": "AO",
        "orm": "ORM",
        "height": "Height",
        "emissive": "Emissive",
        "opacity": "Opacity",
    }.get(role, "Texture")
    base = asset_name or stem
    return f"{TEXTURE_PREFIX}{base}_{suffix}"


def _mesh_object_name_ok(name: str, asset_name: str) -> bool:
    if not name:
        return False
    if name == asset_name:
        return True
    if name.startswith(asset_name + "_"):
        return True
    if name.startswith((STATIC_MESH_PREFIX, SKELETAL_MESH_PREFIX)):
        return True
    return False


def check_naming(
    asset_name: str,
    asset_type: str,
    analysis: dict,
    profile: QualityProfile,
    texture_entries: list[dict] | None = None,
) -> list[RuleResult]:
    """Naming checks from the Blender analysis payload.

    These are warnings, not export blockers: naming can be normalised on the
    Unreal side or by renaming objects, and the brief treats naming as a
    convention rather than a hard asset defect. The asset name itself is
    validated as an error elsewhere.
    """
    results: list[RuleResult] = []
    objects = analysis.get("objects") or []
    materials = analysis.get("materials") or []

    bad_mesh_names = []
    bad_collision_names = []
    bad_lod_names = []
    for record in objects:
        name = str(record.get("name") or "")
        if is_collision_name(name):
            if not re.match(r"^(UCX|UBX|UCP|USP|UBS)_[A-Za-z0-9_]+$", name):
                bad_collision_names.append(name)
            continue
        level = lod_level(name)
        if level is not None:
            base = LOD_RE.sub("", name)
            if not base or not _mesh_object_name_ok(base, asset_name):
                bad_lod_names.append(name)
            continue
        if not _mesh_object_name_ok(name, asset_name):
            bad_mesh_names.append(name)

    if bad_mesh_names:
        results.append(RuleResult(
            rule="naming.mesh_objects",
            stage="naming",
            status="warning",
            message=(
                f"Mesh object name(s) do not follow SM_/SK_ or '{asset_name}' "
                f"convention: {', '.join(bad_mesh_names)}."),
            details={"objects": bad_mesh_names, "asset_name": asset_name},
            owner="blender",
            remediation="Rename mesh objects to SM_<name> (static) or SK_<name> (skeletal).",
            suggested_tools=["rename_object"],
        ))
    else:
        results.append(RuleResult(
            rule="naming.mesh_objects", stage="naming", status="passed",
            message="Mesh object names follow the SM_/SK_ convention."))

    if bad_collision_names:
        results.append(RuleResult(
            rule="naming.collision",
            stage="naming",
            status="warning",
            message=(
                "Collision objects should start with UCX_/UBX_/UCP_/USP_/UBS_: "
                f"{', '.join(bad_collision_names)}."),
            details={"objects": bad_collision_names},
            owner="blender",
            remediation="Rename collision objects with a UCX_/UBX_/UCP_/USP_ prefix.",
            suggested_tools=["rename_object"],
        ))
    elif any(is_collision_name(str(r.get("name") or "")) for r in objects):
        results.append(RuleResult(
            rule="naming.collision", stage="naming", status="passed",
            message="Collision objects use Unreal collision prefixes."))

    if bad_lod_names:
        results.append(RuleResult(
            rule="naming.lods",
            stage="naming",
            status="warning",
            message=f"LOD objects should be named <mesh>_LOD<n>: {', '.join(bad_lod_names)}.",
            details={"objects": bad_lod_names},
            owner="blender",
            remediation="Use create_lod or rename LOD copies to <mesh>_LOD0, _LOD1, ...",
            suggested_tools=["create_lod", "rename_object"],
        ))

    bad_materials = [
        str(m) for m in materials
        if not str(m).startswith(MATERIAL_PREFIXES)
    ]
    if bad_materials:
        results.append(RuleResult(
            rule="naming.materials",
            stage="naming",
            status="warning",
            message=f"Material names should start with M_ or MI_: {', '.join(bad_materials)}.",
            details={"materials": bad_materials},
            owner="blender",
            remediation="Rename materials with an M_/MI_ prefix before building the master material library.",
            suggested_tools=["create_material", "assign_material"],
        ))
    elif materials:
        results.append(RuleResult(
            rule="naming.materials", stage="naming", status="passed",
            message="Material names use the M_/MI_ prefix convention."))

    entries = texture_entries
    if entries is None:
        entries = [
            {"name": img.get("name", "")}
            for img in (analysis.get("images") or [])
        ]
    bad_textures = [
        str(e.get("name") or "") for e in entries
        if e.get("name") and not str(e.get("name")).startswith(TEXTURE_PREFIX)
    ]
    if bad_textures:
        results.append(RuleResult(
            rule="naming.textures",
            stage="naming",
            status="warning",
            message=f"Texture names should start with T_: {', '.join(bad_textures)}.",
            details={"textures": bad_textures},
            owner="blender",
            remediation="Name PBR textures T_<Asset>_<Role> before export so Unreal imports them predictably.",
            suggested_tools=["execute_blender_python"],
        ))
    elif entries:
        results.append(RuleResult(
            rule="naming.textures", stage="naming", status="passed",
            message="Texture names use the T_ prefix convention."))

    return results
