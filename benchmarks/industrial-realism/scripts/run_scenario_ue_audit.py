"""Run Scenario MIT ue_audit + ue_light verification inside live UE 5.8.4 Editor-Cmd."""

import json
import sys
from pathlib import Path

import unreal

SDK_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(SDK_ROOT / "unreal" / "Python" / "scenario_unreal_expert"))

import ue_audit  # noqa: E402
import ue_light  # noqa: E402

MAP_PATH = "/Game/IndustrialRealism/Maps/L_IndustrialRealism"
OUT_JSON = SDK_ROOT / "evidence" / "Runtime" / "scenario_ue_audit_v24.json"


def main():
    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    level_sub.load_level(MAP_PATH)

    audit_rep = ue_audit.audit_assets(
        [
            "/Game/IndustrialRealism/Props",
            "/Game/IndustrialRealism/Materials",
        ]
    )
    verdict = ue_audit.verdict(audit_rep, profile="game")

    # Collect live PostProcessVolume and Light facts for Scenario ue_light lints
    lights = []
    ppvs = []
    for act in actor_sub.get_all_level_actors():
        if isinstance(act, unreal.PostProcessVolume):
            settings = act.settings
            ppvs.append(
                {
                    "name": act.get_actor_label(),
                    "unbound": bool(act.unbound),
                    "min_ev100": float(settings.auto_exposure_min_brightness),
                    "max_ev100": float(settings.auto_exposure_max_brightness),
                    "bloom_intensity": float(settings.bloom_intensity),
                }
            )
        elif isinstance(act, unreal.Light):
            comp = act.light_component
            kind = type(act).__name__
            entry = {
                "name": act.get_actor_label(),
                "type": kind,
                "intensity": float(comp.intensity),
                "units": str(comp.intensity_units) if hasattr(comp, "intensity_units") else "Unitless",
                "use_temperature": bool(comp.use_temperature) if hasattr(comp, "use_temperature") else False,
                "temperature": float(comp.temperature) if hasattr(comp, "temperature") else 6500.0,
                "contact_shadow_length": float(comp.contact_shadow_length) if hasattr(comp, "contact_shadow_length") else 0.0,
                "cast_shadows": bool(comp.cast_shadows),
            }
            lights.append(entry)

    sm_facts = []
    for a in audit_rep.get("assets", []):
        if a.get("class") == "StaticMesh":
            sm_obj = unreal.load_asset(a["path"])
            bs = sm_obj.get_editor_property("body_setup") if sm_obj else None
            agg = bs.get_editor_property("agg_geom") if bs else None
            convex_n = len(agg.get_editor_property("convex_elems")) if agg else -1
            sm_facts.append({"path": a["path"], "facts": a.get("facts"), "convex_elems_len": convex_n})

    out = {
        "ue_version": unreal.SystemLibrary.get_engine_version(),
        "map": MAP_PATH,
        "ue_audit_summary": verdict,
        "ue_audit_asset_count": len(audit_rep.get("assets", [])),
        "static_mesh_details": sm_facts,
        "live_ppv_count": len(ppvs),
        "live_ppvs": ppvs,
        "live_light_count": len(lights),
        "live_lights_sample": lights[:15],
        "ue_light_thresholds_loaded": hasattr(ue_light, "THRESHOLDS"),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"SCENARIO_UE_AUDIT_WRITTEN {OUT_JSON}")


if __name__ == "__main__":
    main()
