# Resource discovery

Reused the 69-archive SDK vault and existing spatial/kernel source audits. No new archives or packages were required. The relevant comparison set includes Rust scoped threads versus Rayon, Unreal Tasks and Mass, Epic Render Dependency Graph, Windows D3D11 and DXGI, Unreal Data Validation, RecastNavigation and the SDK's own performance and validation layers. Pinned vault provenance is carried forward rather than retagging public heads. [Kernel vault review](../spatial-simulation-engineering/kernel-resource-review.json)

| Classification | Candidate | Finding |
| --- | --- | --- |
| A | UE 5.8 documentation and locally installed 5.8.4 editor | Native lifecycle, game-thread ownership, Mass, Recast, RDG and validation remain native responsibilities. Engine binaries/source remain local under their license. |
| B | SDK core, MCP, rendering, assets and telemetry | The existing scheduler, world-state digest, shader validation, hardware inspection and performance analyzer provided the implementation foundation. |
| A | Windows SDK D3D11, DXGI and DXC | Windows-only standalone compute evidence on installed RTX 2050. Existing driver and compiler. No redistributed runtime binaries. |
| D | Rayon and previously audited Flecs, RecastNavigation and Random123 | Architectural and algorithm references. Scoped workers cover the present CPU case. No scheduler crate or additional native nav engine. |
| E | New wgpu/CUDA engine for this workload | Small transfers dominate the measured kernel path. A separate production backend would add installation, maintenance and device validation work without measured advantage. |

Selected systems use Rust or compiled native C++ where platform APIs require it, and Python for disposable editor automation. Source paths, revision scope, license notes and security boundaries appear in [machine-readable provenance](RESOURCE_PROVENANCE.json). [Unreal Tasks](https://dev.epicgames.com/documentation/unreal-engine/tasks-system-in-unreal-engine) · [UE 5.8 render graph](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-dependency-graph-in-unreal-engine) · [Unreal Insights](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-reference-in-unreal-engine-5)
