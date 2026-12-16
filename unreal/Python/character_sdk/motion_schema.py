"""Normalized Character Motion Format v1.0.0 (MIT, SDK-Original).

Matches `sdk_assets::character::CharacterMotionClip` in Rust. Preserves tracking gaps
and occluded joints honestly rather than synthesizing undocumented motion.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

CHARACTER_MOTION_SCHEMA_VERSION = "1.0.0"


def normalize_gltf_y_up_to_unreal_z_up(pos_xyz_m: Tuple[float, float, float]) -> Tuple[float, float, float]:
    """Convert glTF right-handed Y-up meters into Unreal left-handed Z-up centimeters."""
    x_m, y_m, z_m = pos_xyz_m
    return (round(x_m * 100.0, 4), round(-z_m * 100.0, 4), round(y_m * 100.0, 4))


def validate_motion_clip_dict(clip: Dict[str, Any]) -> Dict[str, Any]:
    """Validate normalized character motion clip dictionaries matching Rust contracts."""
    errors: List[str] = []
    warnings: List[str] = []

    if clip.get("schema_version") != CHARACTER_MOTION_SCHEMA_VERSION:
        errors.append(f"Unsupported schema_version: {clip.get('schema_version')!r}")
    fps = float(clip.get("frame_rate_fps", 0.0))
    if not math.isfinite(fps) or fps <= 0.0:
        errors.append("frame_rate_fps must be finite and > 0")

    prov = clip.get("provenance", {})
    if prov.get("synthesized_gap_fill") is True:
        errors.append("provenance.synthesized_gap_fill=true violates capture integrity policy")

    bones = clip.get("bone_hierarchy", [])
    frames = clip.get("frames", [])
    if not bones:
        errors.append("bone_hierarchy must not be empty")
    if not frames:
        errors.append("frames must not be empty")

    bone_names = {b.get("name") for b in bones if isinstance(b, dict) and b.get("name")}
    prev_ts = None
    occluded = 0
    missing_events = 0

    for fr in frames:
        ts = float(fr.get("timestamp_sec", -1.0))
        if not math.isfinite(ts) or ts < 0.0 or (prev_ts is not None and ts <= prev_ts):
            errors.append(f"Frame {fr.get('frame_index')} has non-monotonic or invalid timestamp {ts}")
        prev_ts = ts
        missing_events += len(fr.get("missing_joints", []))

        for joint_map_key in ("joint_transforms", "finger_transforms"):
            for jname, sample in fr.get(joint_map_key, {}).items():
                if sample.get("occluded"):
                    occluded += 1
                conf = float(sample.get("confidence", -1.0))
                if not (0.0 <= conf <= 1.0):
                    errors.append(f"Frame {fr.get('frame_index')} joint {jname} invalid confidence {conf}")
                q = sample.get("rotation_xyzw", [0.0, 0.0, 0.0, 1.0])
                norm = math.sqrt(sum(float(v) * float(v) for v in q))
                if abs(norm - 1.0) > 0.05:
                    errors.append(f"Frame {fr.get('frame_index')} joint {jname} non-unit quat norm={norm:.4f}")

        for bs_name, w in fr.get("facial_blendshapes", {}).items():
            wf = float(w)
            if not math.isfinite(wf) or wf < 0.0 or wf > 1.0:
                errors.append(f"Frame {fr.get('frame_index')} blendshape {bs_name} out of [0,1]: {wf}")

    if occluded > 0:
        warnings.append(f"{occluded} occluded joint samples preserved honestly")
    if missing_events > 0:
        warnings.append(f"{missing_events} missing_joints entries preserved honestly")

    return {
        "valid": len(errors) == 0,
        "schema_version": clip.get("schema_version"),
        "frame_count": len(frames),
        "bone_count": len(bone_names),
        "occluded_sample_count": occluded,
        "missing_joint_events": missing_events,
        "errors": errors,
        "warnings": warnings,
    }


def save_motion_clip(clip: Dict[str, Any], out_path: Path) -> Dict[str, Any]:
    rep = validate_motion_clip_dict(clip)
    if not rep["valid"]:
        raise ValueError(f"Invalid CharacterMotionClip: {'; '.join(rep['errors'])}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(clip, indent=2), encoding="utf-8")
    return rep
