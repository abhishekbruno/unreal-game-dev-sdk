# Provenance and Licenses — `ue-computational-geometry-core`

## Original SDK work

All guidance, schemas, workflows and the Rust implementation in `crates/sdk-geometry/src/mesh.rs` are original SDK work (no third-party source code copied). The Rust module has no third-party geometry dependencies beyond the workspace's `serde`, `serde_json`, `sdk-core` and `sdk-security`.

## Inspected external references (ideas only, no code vendoring)

| Resource | License verified | What was learned | Disposition |
| --- | --- | --- | --- |
| `zeux/meshoptimizer` (cloned `67a14bf484`) | MIT | Vertex-cache ACMR ordering concept, cluster/overdraw-driven simplification concepts | Accepted as algorithm reference; original Rust reimplementation only |
| `elalish/manifold` (cloned `48cd5251f7`) | Apache-2.0 | Watertight/manifold guarantees, robust boolean expectations | Accepted as concept reference; no code copied |
| `CGAL/cgal` (GitHub API metadata + license file) | NOASSERTION (GPL/LGPL + commercial terms) | Computational geometry taxonomy | Rejected for vendoring; concepts only |
| `libigl/libigl` (license file inspected at pinned commit) | GPL-3.0 wrapper / core MPL-2.0 | Mesh processing taxonomy | Rejected for vendoring; reference only |
| `BrunoLevy/geogram` | BSD-3-Clause (reported) | Robust geometry kernel concepts | Reference only; not needed for triangle diagnostics |
| `mapbox/earcut`, `mapbox/delaunator` (cloned, ISC) | ISC | Triangulation reference taxonomy | Not vendored; kernel avoids extra deps |
| `Stoeoef/spade` (cloned, Apache-2.0/MIT) | Apache-2.0/MIT | Delaunay terminology | Not vendored |

No upstream archives, source files, or generated assets are committed to git. Raw clones remain under gitignored `.local/resource-vault/extracted/arc02-research/`.

## Native UE header inspection

Unreal Engine 5.8.4 headers in `D:\UE_5.8\Engine` were read (not copied) to describe public Geometry Script APIs. Epic's engine source is EULA-restricted and stays outside the repository; only API names, signatures and guidance appear in this skill.
