# Native Unreal implementation

UE 5.8.4 build 58902052 was checked locally. PhysicsSettings exposes substepping and async fixed-step controls. PrimitiveComponent exposes CCD. NetworkPhysicsComponent provides the native replication component. GeometryCollectionComponent, FieldSystemComponent, PhysicalMaterial, and PhysicsConstraintComponent were located. The installed plugin descriptors include Chaos Cloth, Flesh, Vehicles, Water, Niagara Fluids, Chaos Visual Debugger and Geometry Scripting. Check the project plugin configuration and target support before use.

For an approved native fixture, duplicate a simple map into a disposable project, record engine/build and plugins, capture baseline behavior, adjust one variable, and compare actor/component state, collision events and local Insights or Chaos Visual Debugger traces. Obtain operator approval before authoring or saving packages. Use source and header verification to confirm API availability.

[Chaos Visual Debugger](https://dev.epicgames.com/documentation/en-us/unreal-engine/chaos-visual-debugger-in-unreal-engine) Â· [Networked Physics](https://dev.epicgames.com/documentation/en-us/unreal-engine/networked-physics-in-unreal-engine) Â· [Chaos Destruction](https://dev.epicgames.com/documentation/en-us/unreal-engine/destruction-overview)
