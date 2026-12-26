# Environmental wind workflow

Define a shared weather snapshot with base velocity, gust strength, phase and tick. Convert meters per second to centimeters per second at native boundaries that consume Unreal distance units. Publish direction and strength through a Material Parameter Collection for world-space foliage deformation. Use separate gains and frequency bands for trunk, branches and leaves. Drive Niagara advection through user parameters and hand off cloth to its native wind controls. Sample one stable phase per cell and blend across borders. Use artist-authored shelter volumes or simple visibility traces. Confirm calm, steady, gust and shelter cases in a fixed camera capture and inspect shadow and WPO bounds at distance.

Use disposable fixtures and the existing operator review boundary for Unreal writes. Record engine build, plugin set, input snapshot and observed result.
