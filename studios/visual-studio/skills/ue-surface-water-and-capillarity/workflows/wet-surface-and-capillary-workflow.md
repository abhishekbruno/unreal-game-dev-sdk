# Wet surface and capillary workflow

1. **Scope**: list surface classes (asphalt, concrete, glass, brick, wood, metal, roof) and zones; record drainage/shelter masks, desired states, time scale.
2. **Offline masks**: take heightfield/slope/shelter data; run `templates/surface_runoff_mask.py --self-test` then on real heightfield; save depression depth, flow direction, slope and shelter maps. Keep outputs in `.local/` or project content as appropriate.
3. **Shared snapshot**: define schema `schemas/wetness-state.schema.json`; create MPC (`RainIntensity`, `WetnessBias`, `TemperatureC`, `WindDir`, `TimeSeconds`) and C++/Blueprint holder for per-zone/per-cell film and puddle.
4. **Material functions**: build wet darkening/roughness/ripple layers; gate puddles by up-facing normal + depression depth; implement porous-wall capillary band; implement UV-local gravity-aligned window droplets and trails.
5. **Runtime update**: fixed low-frequency update for film/puddle/infiltration; mirror to MPC/RVT; interpolate visual parameters; avoid per-frame full-grid work.
6. **Coupling**: expose `GetWetnessAt` for traction, splashes and stain seeds; read weather forcing from `ue-dynamic-weather`; read soil infiltration state from `ue-soil-and-ground-interaction`.
7. **Capture & verify**: dry -> rain onset -> peak -> drying at fixed camera; sheltered vs exposed; window close-up; check puddles only in basins, no wetness under roofs, correct rivulet direction.
8. **Benchmark**: record material/RVT cost and frame times with `ue-environmental-simulation-profiling`; reduce RVT resolution/ripple detail on Low tier.
9. **Persist**: save wetness/puddle state per zone; reload and confirm consistency.
