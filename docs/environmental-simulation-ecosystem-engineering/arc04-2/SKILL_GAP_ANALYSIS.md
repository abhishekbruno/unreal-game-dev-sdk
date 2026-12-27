# Skill gap analysis (ARC 04.2)

Baseline before ARC 04.2: 193 skills / 297 capabilities. ARC 04.1 specialists covered shared weather state, wind, precipitation/surface response and biome lifecycle; terrain erosion, fluid interaction, volumetric rendering and asset patina existed as neighbours.

## Gaps against the 15 mandatory responsibilities

| Mandatory responsibility | Coverage decision |
| --- | --- |
| Surface water and capillary action | New specialist ue-surface-water-and-capillarity; extended ue-precipitation-and-surface-response. |
| Ocean and coastal simulation | New specialist ue-ocean-and-coastal-simulation. |
| Computational botany | New specialist ue-computational-botany. |
| Volumetric atmosphere | Extended existing ue-volumetric-rendering, ue-volumetric-clouds, ue-atmospheric-scattering and ue-dynamic-weather instead of duplicating a fifth skill. |
| Environmental weathering and decay | New specialist ue-weathering-and-decay-simulation; cross-linked pbr-patina-weathering. |
| Snow, ice and cryosphere | New specialist ue-snow-ice-cryosphere. |
| Environmental disturbance and recovery | New specialist ue-environmental-disturbance-recovery; extends ue-biome-ecosystem-engineering. |
| Geospatial world | New specialist ue-geospatial-world-integration. |
| Photogrammetry and terrain reconstruction | New specialist ue-photogrammetry-terrain-reconstruction. |
| Environmental fluid dynamics | New specialist ue-environmental-fluid-dynamics; cross-linked ue-fluid-interaction-engineering. |
| Soil and ground interaction | New specialist ue-soil-and-ground-interaction; cross-linked material and vehicle physics skills. |
| Visual quality assessment | New specialist ue-environmental-visual-assessment. |
| Environmental simulation profiling | New specialist ue-environmental-simulation-profiling. |
| Multiscale environmental simulation | New specialist ue-multiscale-environmental-simulation. |
| Environmental data assimilation | New specialist ue-environmental-data-assimilation. |

## Extensions to existing skills

Thirteen existing ARC 04.1 and neighbour skills received explicit ARC 04.2 handoff sections with shared snapshot, state and verification contracts: ue-precipitation-and-surface-response, ue-environmental-wind, ue-dynamic-weather, ue-biome-ecosystem-engineering (also relocated to canonical world-studio and de-duplicated), ue-volumetric-rendering, ue-volumetric-clouds, ue-atmospheric-scattering, ue-terrain-erosion-simulation, ue-fluid-interaction-engineering, pbr-patina-weathering, ue-niagara-environmental-fx, ue-material-physics-engineering and ue-vehicle-physics-engineering.

## Outcome

Totals increase from 193 to 207 skills and from 297 to 311 capabilities; all 14 new capabilities are knowledge-only native handoffs with documented boundaries. 24 legacy skills whose bodies exceeded 24,000 bytes were remediated by moving trailing sections into references/extended-guidance.md (see SKILL_LENGTH_REMEDIATION.md).
