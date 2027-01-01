# Phase 1 Normal Map Audit

Documented mapping (OpenGL Y+ -> DirectX Y-) requires exactly one green-channel flip.

Implementation evidence:
- `unreal/Python/scenario_unreal_expert/ue_materials.py` references flip_green_channel and BC5 normal groups.
- `unreal/Python/scenario_unreal_expert/ue_pipeline.py` sets `flip_green_channel=True`.
- `studios/.../ue-pipeline-automation` references OpenGL green-channel flip.

No code change made in this phase; documentation already states never apply both. Validation fixture added: `tests/test_normal_map_polarity.py`.
