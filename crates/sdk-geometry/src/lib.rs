//! Unreal Game Development SDK deterministic geometry and terrain kernel.
//!
//! This crate intentionally contains original algorithm implementations with no
//! third-party geometry dependencies. It covers:
//! - triangle mesh diagnostics, welding, vertex-cache reordering and cluster LOD;
//! - signed-distance-field CSG and Surface Nets isosurface extraction;
//! - deterministic hydraulic/thermal heightfield erosion and hydrology analysis;
//! - parametric building massing/facade generation;
//! - deterministic UV island shelf packing.
//!
//! Unreal Engine consumption: the JSON meshes and heightfields are imported into
//! native `.uasset` files through Geometry Script (`UDynamicMesh`, `AppendBuffersToMesh`,
//! `CreateNewStaticMeshAssetFromMesh`) or Landscape import, not by this crate.

pub mod architecture;
pub mod mesh;
pub mod sdf;
pub mod terrain;
pub mod uv;

pub use architecture::{BuildingReport, BuildingSpec, DetailLevel, RoofSpec, generate_building};
pub use mesh::{
    CacheReport, MeshInput, MeshOptimizeReport, MeshOptimizeRequest, MeshReport, SimplifyReport,
    WeldReport, cluster_simplify, inspect, optimize, vertex_cache_reorder, weld,
};
pub use sdf::{SdfMeshReport, SdfMeshRequest, SdfNode, mesh_sdf};
pub use terrain::{
    AccumulationCell, HydraulicErosionParams, HydrologyParams, HydrologyReport,
    TerrainErosionRequest, TerrainSimulationReport, ThermalErosionParams, analyze_hydrology,
    encode_height16, simulate_erosion,
};
pub use uv::{UvIsland, UvPackReport, UvPackRequest, UvPlacement, pack_uv};
