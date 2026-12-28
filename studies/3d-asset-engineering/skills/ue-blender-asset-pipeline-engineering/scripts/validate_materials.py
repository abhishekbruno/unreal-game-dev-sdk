"""Material validation for Blender-to-Unreal 5.8 asset pipeline.

Run inside Blender Python. Importable outside Blender (bpy is imported lazily)
for structure checking without a live Blender session.
"""
PRINCIPLED_BSDF = "Principled BSDF"
MAX_DEFAULT_SLOTS = 8
COLOR_SPACE_MAP = {
    "Base Color": "sRGB",
    "Emission": "sRGB",
    "Normal": "Non-Color",
    "Roughness": "Non-Color",
    "Metallic": "Non-Color",
    "Ambient Occlusion": "Non-Color",
}


def _get_bpy():
    try:
        import bpy  # type: ignore
        return bpy
    except ImportError:
        return None


def _node_tree(material):
    if material is None:
        return None
    if getattr(material, "use_nodes", False) and material.node_tree:
        return material.node_tree
    return None


def _bsdf_nodes(node_tree):
    if node_tree is None:
        return []
    return [n for n in node_tree.nodes if n.type == "BSDF_PRINCIPLED"]


def validate_material(material, max_slots=None):
    """Validate a single Blender material for Unreal export.

    Returns a JSON-safe report dict. Non-destructive.
    """
    errors = []
    report = {
        "name": material.name,
        "uses_nodes": getattr(material, "use_nodes", False),
        "principled_bsdf": False,
        "bsdf_count": 0,
        "texture_slots": 0,
        "image_textures": [],
        "missing_images": [],
        "passed": False,
        "errors": errors,
    }
    if max_slots is None:
        max_slots = MAX_DEFAULT_SLOTS
    node_tree = _node_tree(material)
    if node_tree is None:
        errors.append("Material does not use nodes")
        report["passed"] = False
        return report
    bsdf_nodes = _bsdf_nodes(node_tree)
    report["bsdf_count"] = len(bsdf_nodes)
    report["principled_bsdf"] = any(
        n.name == PRINCIPLED_BSDF or n.get(PRINCIPLED_BSDF) for n in bsdf_nodes
    ) or len(bsdf_nodes) > 0
    if not report["principled_bsdf"]:
        errors.append("Material does not use Principled BSDF")
    # Image texture nodes
    for node in node_tree.nodes:
        if node.type == "TEX_IMAGE":
            report["texture_slots"] += 1
            img = getattr(node, "image", None)
            if img is None:
                report["missing_images"].append(node.name)
                errors.append(f"Image texture node {node.name} has no image")
            else:
                report["image_textures"].append(img.name)
                colorspace = getattr(img, "colorspace_settings", None)
                if colorspace is not None:
                    report.setdefault("color_spaces", {})[img.name] = getattr(
                        colorspace, "name", "unknown"
                    )
    report["passed"] = len(errors) == 0
    return report


def validate_materials(obj, max_slots=MAX_DEFAULT_SLOTS):
    """Validate all materials assigned to a mesh object.

    Returns a JSON-safe report dict.
    """
    bpy = _get_bpy()
    errors = []
    results = []
    report = {
        "object": obj.name,
        "material_count": 0,
        "max_slots": max_slots,
        "within_slot_budget": True,
        "materials": results,
        "passed": False,
        "errors": errors,
    }
    if obj.type != "MESH":
        errors.append("Object is not a mesh")
        return report
    materials = list(obj.data.materials)
    report["material_count"] = len(materials)
    if len(materials) > max_slots:
        errors.append(f"Material slot count {len(materials)} exceeds budget {max_slots}")
        report["within_slot_budget"] = False
    for material in materials:
        if material is None:
            results.append({"name": None, "passed": False, "errors": ["Empty material slot"]})
            errors.append("Empty material slot")
            continue
        result = validate_material(material, max_slots=max_slots)
        results.append(result)
        if not result["passed"]:
            errors.extend(f"{material.name}: {e}" for e in result["errors"])
    report["passed"] = len(errors) == 0
    return report


def validate_all_materials(objects, max_slots=MAX_DEFAULT_SLOTS):
    """Validate materials across a list of objects. Returns aggregated report."""
    errors = []
    per_object = []
    report = {
        "object_count": len(objects),
        "per_object": per_object,
        "passed": False,
        "errors": errors,
    }
    for obj in objects:
        result = validate_materials(obj, max_slots=max_slots)
        per_object.append(result)
        if not result["passed"]:
            errors.extend(f"{obj.name}: {e}" for e in result["errors"])
    report["passed"] = len(errors) == 0
    return report
