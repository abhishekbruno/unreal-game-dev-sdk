# Native Unreal 5.8.4

The local engine reports build 58902052. Headers confirm WindDirectionalSourceComponent, SkyAtmosphereComponent, VolumetricCloudComponent, RuntimeVirtualTextureComponent and WorldPartitionSubsystem. MaterialParameterCollectionInstance supports named scalar and vector updates. NiagaraComponent exposes named float and vector parameters.

Use a world-owned controller with versioned fixed-tick state. Push global wetness/wind to MPC and use local landscape masks or RVT assets for spatial variation. Set Niagara user parameters on the receiving component and verify systems are enabled before triggering rain. The Water, PCG, PCGBiomeCore and PCGBiomeSample descriptors exist. PCG Biome Core is experimental and depends on PCG and PCGGeometryScriptInterop. Confirm each required plugin on the actual project and fallback to a simple PCG graph when unavailable.

The disposable commandlet verified wind-strength property readback and Sky Atmosphere component creation. This did not compile an environmental C++ module or validate rendered weather.
