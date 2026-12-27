# Capability integration matrix (ARC 04.2)

All 14 new capabilities are knowledge-only native handoffs (KNOWLEDGE_ONLY), preserving the split between offline Rust kernels, guarded external tooling and editor-owned authoring. Existing Rust handlers and capabilities are unchanged.

| Capability ID | Studio | Primary skill | Unreal route | Status | Dependencies |
| --- | --- | --- | --- | --- | --- |
| `surface-water-capillarity-authoring` | visual-studio | `ue-surface-water-and-capillarity` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-surface-water-and-capillarity |
| `ocean-coastal-simulation-authoring` | visual-studio | `ue-ocean-and-coastal-simulation` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-ocean-and-coastal-simulation |
| `environmental-weathering-decay-authoring` | visual-studio | `ue-weathering-and-decay-simulation` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-weathering-and-decay-simulation |
| `snow-ice-cryosphere-authoring` | visual-studio | `ue-snow-ice-cryosphere` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-snow-ice-cryosphere |
| `computational-botany-authoring` | world-studio | `ue-computational-botany` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-computational-botany |
| `disturbance-recovery-authoring` | world-studio | `ue-environmental-disturbance-recovery` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-environmental-disturbance-recovery |
| `geospatial-world-authoring` | world-studio | `ue-geospatial-world-integration` | UNREAL_PYTHON | KNOWLEDGE_ONLY | ue-geospatial-world-integration |
| `photogrammetry-reconstruction-authoring` | world-studio | `ue-photogrammetry-terrain-reconstruction` | UNREAL_PYTHON | KNOWLEDGE_ONLY | ue-photogrammetry-terrain-reconstruction |
| `soil-ground-interaction-authoring` | world-studio | `ue-soil-and-ground-interaction` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-soil-and-ground-interaction |
| `multiscale-environmental-simulation` | world-studio | `ue-multiscale-environmental-simulation` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-multiscale-environmental-simulation |
| `environmental-data-assimilation-authoring` | world-studio | `ue-environmental-data-assimilation` | UNREAL_PYTHON | KNOWLEDGE_ONLY | ue-environmental-data-assimilation |
| `environmental-fluid-dynamics-authoring` | gameplay-studio | `ue-environmental-fluid-dynamics` | UNREAL_CPP | KNOWLEDGE_ONLY | ue-environmental-fluid-dynamics |
| `environmental-visual-assessment` | production-studio | `ue-environmental-visual-assessment` | UNREAL_PYTHON | KNOWLEDGE_ONLY | ue-environmental-visual-assessment |
| `environmental-simulation-profiling` | production-studio | `ue-environmental-simulation-profiling` | UNREAL_PYTHON | KNOWLEDGE_ONLY | ue-environmental-simulation-profiling |

## Existing capabilities reused

- Offline terrain hydrology (terrain-hydrology-analyze, terrain-erosion-simulate) feeds runoff, soil and multiscale workflows.
- Shared weather, wind, precipitation/surface response and biome lifecycle capabilities coordinate with new specialists through the shared environment snapshot contract.
- Existing profiling (ue-profiling-and-optimization), certification (ue-sdk-quality-certification), materials, Niagara and physics capabilities are reused rather than duplicated.

## Totals after integration

- Skills: 193 -> 207 (+14)
- Capabilities: 297 -> 311 (+14, all KNOWLEDGE_ONLY)
- Capability status distribution: {"BLOCKED": 2, "KNOWLEDGE_ONLY": 190, "NATIVE_RUST": 76, "PARTIALLY_VERIFIED": 38, "READ_ONLY_VERIFIED": 5}
- Skills by studio: {"asset-production-studio": 48, "character-studio": 26, "game-architect": 7, "gameplay-studio": 21, "production-studio": 18, "unreal-core": 13, "visual-studio": 45, "world-studio": 29}
