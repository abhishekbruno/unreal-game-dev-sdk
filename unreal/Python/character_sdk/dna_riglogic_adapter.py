"""Read-only MetaHuman DNA & UE 5.8.4 RigLogic compatibility inspector (MIT, CE-R01)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, List


UE_CHARACTER_PLUGINS = {
    "RigLogic": "Engine/Plugins/Animation/RigLogic/RigLogic.uplugin",
    "MetaHumanSDK": "Engine/Plugins/MetaHuman/MetaHumanSDK/MetaHumanSDK.uplugin",
    "MetaHumanCharacter": "Engine/Plugins/MetaHuman/MetaHumanCharacter/MetaHumanCharacter.uplugin",
    "MetaHumanLiveLink": "Engine/Plugins/MetaHuman/MetaHumanLiveLink/MetaHumanLiveLink.uplugin",
    "PoseSearch": "Engine/Plugins/Animation/PoseSearch/PoseSearch.uplugin",
    "MotionWarping": "Engine/Plugins/Animation/MotionWarping/MotionWarping.uplugin",
    "IKRig": "Engine/Plugins/Animation/IKRig/IKRig.uplugin",
    "ControlRig": "Engine/Plugins/Animation/ControlRig/ControlRig.uplugin",
    "MotionTrajectory": "Engine/Plugins/Experimental/Animation/MotionTrajectory/MotionTrajectory.uplugin",
    "Mover": "Engine/Plugins/Experimental/Mover/Mover.uplugin",
}


def inspect_dna_binary(dna_path: Path) -> Dict[str, Any]:
    """Validate .dna file signature safely without modifying source data."""
    if not dna_path.is_file():
        return {
            "exists": False,
            "path": str(dna_path),
            "valid_dna_signature": False,
            "adapter": "OpenRigLogic (MIT CE-R01)",
            "legacy_dna_calibration_blocked": True,
        }
    raw = dna_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    valid_sig = len(raw) >= 16 and (raw[:3] == b"DNA" or raw[:4] == b"and\x00")
    return {
        "exists": True,
        "path": str(dna_path),
        "size_bytes": len(raw),
        "sha256": sha,
        "valid_dna_signature": valid_sig,
        "adapter": "OpenRigLogic (MIT CE-R01)",
        "legacy_dna_calibration_blocked": True,
        "notes": [] if valid_sig else ["Invalid or non-DNA header; source file left untouched."],
    }


def audit_ue_metahuman_plugins(engine_root: Path) -> Dict[str, Any]:
    """Check installed UE 5.8 character/RigLogic/MetaHuman/PoseSearch plugins."""
    present: List[str] = []
    missing: List[str] = []
    for name, rel in UE_CHARACTER_PLUGINS.items():
        if (engine_root / rel).is_file():
            present.append(name)
        else:
            missing.append(name)
    return {
        "engine_root": str(engine_root),
        "present_plugins": present,
        "missing_plugins": missing,
        "openriglogic_compatible": "RigLogic" in present,
    }
