# Provenance and licenses

- Original SDK guidance, parameter tables, `soil_water_balance.py`, workflows.
- Conceptual references only (no code or text copied):
  - SoilMachine README (MIT per README): procedural soil/terrain synthesis concepts; no code used.
  - SimpleHydrology README (MIT per README): hydrology simulation concepts.
  - landlab (MIT): grid/landscape process concepts.
  - pysheds (GPL-3.0): flow-accumulation concepts; consult only.
  - taichi_elements README (MIT): MPM granular/snow multi-material concepts.
  - mbedward/farsite (US public domain): fuel moisture/drought context.
- Standard soil science / physics textbook relations (water content, field capacity, infiltration, ET) are public domain knowledge.
- Native API notes: UE 5.8.4 `UPhysicalMaterial`, `UMaterialParameterCollection`, `ARuntimeVirtualTextureVolume`, `ALandscapeProxy`, Chaos physics headers; check exact includes/fields in installed headers before implementation.
- No external data or code bundled.
