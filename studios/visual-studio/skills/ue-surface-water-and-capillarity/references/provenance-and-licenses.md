# Provenance and licenses

- SDK-authored guidance: original prose, parameter tables, templates and scripts.
- Conceptual research (not copied):
  - pysheds (GPL-3.0): drainage/flow-accumulation concepts; no code or text adapted.
  - landlab (MIT): landscape/grid concepts.
  - SimpleHydrology (MIT per README): hydrology concept reference.
  - SoilMachine (MIT per README): soil/terrain synthesis concept reference.
  - open-meteo (AGPL-3.0): data format/timing concept reference only; no API dependency.
- Engine verification: UE 5.8.4 headers in `D:\UE_5.8\Engine` checked for `UMaterialParameterCollection`, `ARuntimeVirtualTextureVolume`, `AWaterBodyCustom`/Water plugin presence.
- Templates and scripts in this package are original and deterministic; synthetic test data only.
- Any external assets/textures referenced by users must carry their own licenses; do not ship paid or unlicensed content.
