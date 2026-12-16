# Procedural & External Asset Pipeline

- Prefer native `SDKVisualCore` C++ `UProceduralMeshComponent` / `GeometryScripting` builders for zero-dependency portability.
- Validate external `.glb` containers via `uesdk assets validate --path <file.glb>` before import.
- Tag generated actors with `SDK_MANAGED` ownership metadata.
