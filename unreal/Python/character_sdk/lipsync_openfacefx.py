"""Speech Lip-Sync Adapter powered by MIT OpenFaceFX (CE-R05).

Generates phoneme/viseme curves with coarticulation, ARKit LiveLink CSV,
and CharacterMotionClip v1.0.0 facial animation JSON. Explicitly distinguishes
audio-driven lip synchronization from full emotional facial acting.
"""

from __future__ import annotations

import json
import sys
import wave
from pathlib import Path
from typing import Any, Dict, Optional

from .motion_schema import CHARACTER_MOTION_SCHEMA_VERSION, validate_motion_clip_dict


def _ensure_openfacefx_on_path(sdk_root: Optional[Path] = None) -> bool:
    try:
        import openfacefx  # noqa: F401
        return True
    except ImportError:
        pass
    root = sdk_root or Path(__file__).resolve().parents[3]
    vault_src = (
        root
        / ".local"
        / "resource-vault"
        / "extracted"
        / "character-engineering"
        / "OpenFaceFX"
        / "OpenFaceFX-main"
        / "src"
    )
    if vault_src.is_dir():
        sys.path.insert(0, str(vault_src))
        try:
            import openfacefx  # noqa: F401
            return True
        except ImportError:
            return False
    return False


def write_synthetic_speech_wav(path: Path, duration_sec: float = 2.4, sample_rate: int = 16000) -> Path:
    """Create a deterministic speech-cadence PCM WAV for offline/headless testing."""
    import numpy as np

    n_samples = int(duration_sec * sample_rate)
    t = np.linspace(0.0, duration_sec, n_samples, endpoint=False)
    # Two voiced phrases separated by a clear breath pause around t in [1.05, 1.35]
    env = np.where((t < 1.05) | (t > 1.35), 0.55 * np.abs(np.sin(2.0 * np.pi * 2.5 * t)), 0.0)
    carrier = 0.6 * np.sin(2.0 * np.pi * 145.0 * t) + 0.35 * np.sin(2.0 * np.pi * 440.0 * t)
    pcm = np.clip(env * carrier * 32767.0, -32767, 32767).astype(np.int16)

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm.tobytes())
    return path


def generate_lipsync_package(
    text: str,
    wav_path: Path,
    out_dir: Path,
    fps: float = 60.0,
    sdk_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Run OpenFaceFX pipeline -> ARKit LiveLink CSV + Unreal Curve JSON + CharacterMotionClip."""
    if not _ensure_openfacefx_on_path(sdk_root):
        raise RuntimeError(
            "OpenFaceFX package not importable. Ensure CE-R05 OpenFaceFX is extracted or pip-installed (MIT, numpy-only)."
        )

    import numpy as np
    from openfacefx.pipeline import generate_naive, wav_duration
    from openfacefx.retarget import PRESETS, retarget
    from openfacefx.export_livelink import livelink_csv_string, _ARKIT_52
    from openfacefx.edits import sample as ofx_sample

    duration = wav_duration(str(wav_path))
    viseme_track = generate_naive(text=text, duration=duration, fps=fps)
    arkit_track = retarget(viseme_track, mapping=PRESETS["arkit"])

    csv_text, matched_cols = livelink_csv_string(arkit_track, fps=fps)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "lipsync_livelink.csv"
    csv_path.write_text(csv_text, encoding="utf-8")

    # Build frame-by-frame curve JSON + normalized CharacterMotionClip
    n_frames = max(1, int(round(duration * fps)))
    grid = np.arange(n_frames, dtype=float) / fps
    sampled_channels = {
        ch.name: np.clip(ofx_sample(ch, grid), 0.0, 1.0)
        for ch in arkit_track.channels
    }

    curves_frames = []
    motion_frames = []

    for idx in range(n_frames):
        ts = float(grid[idx])
        fr_curves: Dict[str, float] = {
            name: round(float(vals[idx]), 5)
            for name, vals in sampled_channels.items()
        }
        for req in ("JawOpen", "MouthClose", "MouthFunnel"):
            if req not in fr_curves:
                lower = req.lower()
                for k, v in list(fr_curves.items()):
                    if k.lower() == lower:
                        fr_curves[req] = v
                        break
                fr_curves.setdefault(req, 0.0)

        curves_frames.append({"frame": idx, "timestamp_sec": round(ts, 6), "curves": fr_curves})
        motion_frames.append(
            {
                "frame_index": idx,
                "timestamp_sec": round(ts, 6),
                "joint_transforms": {
                    "head": {
                        "translation": [0.0, 0.0, 155.0],
                        "rotation_xyzw": [0.0, 0.0, 0.0, 1.0],
                        "scale": [1.0, 1.0, 1.0],
                        "confidence": 1.0,
                        "occluded": False,
                    }
                },
                "finger_transforms": {},
                "facial_blendshapes": fr_curves,
                "root_delta": [0.0, 0.0, 0.0],
                "missing_joints": [],
            }
        )

    curves_json_path = out_dir / "lipsync_curves.json"
    curves_payload = {
        "generator": "OpenFaceFX (MIT, CE-R05)",
        "text": text,
        "wav_path": str(wav_path),
        "duration_sec": round(duration, 4),
        "fps": fps,
        "matched_arkit_columns": matched_cols,
        "arkit_schema_count": len(_ARKIT_52),
        "capability_boundary": "Speech viseme/jaw/lip synchronization only; does not represent full emotional facial acting.",
        "frames": curves_frames,
    }
    curves_json_path.write_text(json.dumps(curves_payload, indent=2), encoding="utf-8")

    motion_clip = {
        "schema_version": CHARACTER_MOTION_SCHEMA_VERSION,
        "clip_id": "speech_lipsync_take",
        "skeleton_id": "MetaHuman_Head_ARKit52",
        "axis_up": "UNREAL_Z_UP",
        "unit_system": "centimeters",
        "frame_rate_fps": fps,
        "root_motion_enabled": False,
        "bone_hierarchy": [{"name": "head", "parent": None, "rest_translation": [0.0, 0.0, 155.0], "rest_rotation_xyzw": [0.0, 0.0, 0.0, 1.0]}],
        "frames": motion_frames,
        "provenance": {
            "generator": "OpenFaceFX_MIT_Adapter",
            "resource_id": "CE-R05",
            "license": "MIT",
            "synthesized_gap_fill": False,
        },
        "tracking_warnings": [
            "Generated from acoustic duration + G2P alignment; supply phoneme-aligned timestamps for production dialogue."
        ],
    }
    motion_rep = validate_motion_clip_dict(motion_clip)
    motion_clip_path = out_dir / "speech_motion_clip.json"
    motion_clip_path.write_text(json.dumps(motion_clip, indent=2), encoding="utf-8")

    return {
        "livelink_csv": str(csv_path),
        "curves_json": str(curves_json_path),
        "motion_clip_json": str(motion_clip_path),
        "frame_count": len(motion_frames),
        "duration_sec": round(duration, 4),
        "matched_arkit_columns": matched_cols,
        "motion_validation": motion_rep,
    }
