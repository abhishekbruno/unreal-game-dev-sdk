"""Run Scenario MIT bx_audit against regenerated Blender 4.5.9 industrial props."""

import importlib.util
import json
import sys
from pathlib import Path

SDK_ROOT = Path(__file__).resolve().parents[3]
BX_DIR = SDK_ROOT / "studios" / "asset-production-studio" / "scripts" / "scenario_blender"
GEN_SCRIPT = Path(__file__).resolve().parent / "blender_generate_industrial_props.py"
OUT_JSON = SDK_ROOT / "evidence" / "Assets" / "scenario_bx_audit_v24.json"

sys.path.insert(0, str(BX_DIR))
import bx_audit  # noqa: E402
import bpy  # noqa: E402


def main():
    spec = importlib.util.spec_from_file_location("gen_props", str(GEN_SCRIPT))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    mod.clear_scene()
    out_dir = SDK_ROOT / "benchmarks" / "industrial-realism" / "Saved" / "GeneratedAssets"
    textures = mod.generate_weathered_textures(out_dir / "Textures")
    mats = [
        mod.create_pbr_material("M_Blender_PaintedSteel", (0.22, 0.42, 0.52), 0.20, 0.46, textures=textures),
        mod.create_pbr_material("M_Blender_BrushedSteel", (0.68, 0.71, 0.74), 0.92, 0.30, textures=(None, textures[1], textures[2])),
        mod.create_pbr_material("M_Blender_DarkIron", (0.14, 0.15, 0.17), 0.85, 0.52, textures=(None, textures[1], textures[2])),
        mod.create_pbr_material("M_Blender_SafetyRed", (0.68, 0.08, 0.06), 0.12, 0.38, textures=(None, textures[1], textures[2])),
        mod.create_pbr_material("M_Blender_BrassGauge", (0.78, 0.62, 0.24), 0.95, 0.24, textures=(None, textures[1], textures[2])),
        mod.create_pbr_material("M_Blender_AmberIndicator", (0.95, 0.55, 0.10), 0.0, 0.20, textures=None, emission=(0.95, 0.55, 0.10), emission_strength=0.6),
    ]
    col1 = mod.ensure_collection("ManifoldAudit")
    manifold, _ = mod.build_high_pressure_manifold(col1, mats[:5])
    col2 = mod.ensure_collection("SwitchgearAudit")
    switchgear, _ = mod.build_switchgear_cabinet(col2, mats)

    results = {}
    for obj in (manifold, switchgear):
        rep = bx_audit.audit(obj, evaluated=True)
        results[obj.name] = rep

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(f"SCENARIO_BX_AUDIT_WRITTEN {OUT_JSON}")


if __name__ == "__main__":
    main()
