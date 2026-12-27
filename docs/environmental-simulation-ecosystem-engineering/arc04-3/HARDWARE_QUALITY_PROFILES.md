# Hardware-Adaptive Quality Profiles (ARC 04.3)

## Basis

These profiles are derived from ARC 04.2 environmental specialist performance notes (RTX 2050 4 GB VRAM baseline) and existing SDK hardware profiles. They are ESTIMATES pending measured benchmark validation.

## Quality profiles

### Low quality (RTX 2050, 720p, interactive target 30+ FPS)

| Setting | Value | Basis |
|---|---|---|
| Vegetation density | Sparse (~25% of high) | Estimated |
| Foliage instance count | ~500 | Estimated |
| Particle count | Capped at 2000 | Estimated |
| Niagara scalability | Low | Estimated |
| Shadow resolution | 1024 | Estimated |
| Volumetric cloud quality | Disabled | Estimated |
| Fog quality | Low (Exponential Height Fog only) | Estimated |
| Water resolution | Low (no refraction) | Estimated |
| Material complexity | Simple (1-2 layers) | Estimated |
| Texture resolution | 512 max | Estimated |
| Texture streaming | Aggressive | Estimated |
| Simulation update frequency | 1-5 Hz | Estimated |
| Simulation resolution | Low | Estimated |
| Environmental LOD | Aggressive | Estimated |
| Caching | Enabled (baked masks) | Estimated |
| CPU/GPU distribution | CPU-heavy | Estimated |

### Medium quality (RTX 2050, 1080p, interactive target 30 FPS)

| Setting | Value | Basis |
|---|---|---|
| Vegetation density | Moderate (~50% of high) | Estimated |
| Foliage instance count | ~1500 | Estimated |
| Particle count | Capped at 5000 | Estimated |
| Niagara scalability | Medium | Estimated |
| Shadow resolution | 2048 | Estimated |
| Volumetric cloud quality | Low | Estimated |
| Fog quality | Medium | Estimated |
| Water resolution | Medium (simple refraction) | Estimated |
| Material complexity | Moderate (2-3 layers) | Estimated |
| Texture resolution | 1024 max | Estimated |
| Texture streaming | Balanced | Estimated |
| Simulation update frequency | 5-10 Hz | Estimated |
| Simulation resolution | Medium | Estimated |
| Environmental LOD | Moderate | Estimated |
| Caching | Enabled | Estimated |
| CPU/GPU distribution | Balanced | Estimated |

### High quality (RTX 2050, 1080p, interactive target 20-30 FPS)

| Setting | Value | Basis |
|---|---|---|
| Vegetation density | Dense | Estimated |
| Foliage instance count | ~3000 | Estimated |
| Particle count | Capped at 10000 | Estimated |
| Niagara scalability | High | Estimated |
| Shadow resolution | 4096 | Estimated |
| Volumetric cloud quality | Medium | Estimated |
| Fog quality | High (local volumes) | Estimated |
| Water resolution | High (refraction + caustics) | Estimated |
| Material complexity | High (3+ layers) | Estimated |
| Texture resolution | 2048 max | Estimated |
| Texture streaming | Standard | Estimated |
| Simulation update frequency | 10-20 Hz | Estimated |
| Simulation resolution | High | Estimated |
| Environmental LOD | Conservative | Estimated |
| Caching | Enabled (selective baking) | Estimated |
| CPU/GPU distribution | GPU-aware | Estimated |

### Cinematic quality (offline rendering, no interactive target)

| Setting | Value | Basis |
|---|---|---|
| All settings | Maximum/Epic | Estimated |
| Simulation update frequency | Every frame | Estimated |
| Caching | Disabled (full simulation) | Estimated |

## Measurement status

**ALL VALUES ARE ESTIMATES.** No measured benchmarks are available because the UE Editor cannot launch in this headless environment. When benchmarks are executed, measured values will replace estimates and this document will be updated.

## Integration

Validated recommendations are integrated into:
- `ue-environmental-simulation-profiling` — performance guidance
- Each environmental specialist skill — Performance and Hardware Notes section
- Hardware-adaptive quality tiers in the SDK router
