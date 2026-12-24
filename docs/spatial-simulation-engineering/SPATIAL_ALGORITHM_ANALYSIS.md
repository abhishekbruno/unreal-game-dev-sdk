# Spatial algorithms

| Method | Best fit | Principal cost or failure mode | SDK disposition |
| --- | --- | --- | --- |
| Sparse uniform grid / spatial hash | Many moving points, bounded local queries and stable cell size | Empty cells dominate huge query boxes. Skewed cells approach full scans. Retain full coordinate keys to distinguish hash collisions. | P0 sparse ordered grid with exact filter, caps and a scan oracle. |
| Quadtree / octree / loose octree | Variable density, hierarchical region rejection, extents | Depth and boundary churn. Loose bounds trade fewer moves for more overlap. Degenerate distributions need stop criteria. | Compare using native Mass octree patterns; defer a second hierarchy. |
| BVH with refit/rebuild | Mixed extents, frustum/ray/AABB candidates and mostly coherent movement | Refits can preserve degraded topology. Periodically compare traversal cost against a rebuild using the same snapshots. | Probe native queries; compare local Parry/Rapier and Jolt patterns. |
| KD-tree | Read-heavy point nearest and radius queries | Median splits work well for low-dimensional balanced data; rebuild or rebalance under high churn. | nanoflann is a comparison reference. |
| R*-tree | Clusters of rectangles, varying extents, nearest and spatial ranges | Splits and forced reinsertion increase update work; bounding-box overlap can force many node visits. | rstar is the contingency for proven multi-extent workloads. |
| Morton order | Locality-preserving sorting of quantized integer keys and tree builds | Interleaving has finite bit width and discontinuities. A Morton interval needs exact spatial filtering. | Candidate for checkpoint sort/build experiments. |

Grid cell membership uses signed floor division. Exact distance uses squared deltas and a stable-ID tie break. A frustum or AABB stage can use conservative cell overlap with an exact downstream object test if a profile requires it. Large world positions need an explicit world/coordinate-frame ID and origin conversion with bounded coordinates and rounding. Cross-frame queries require conversion before indexing.

Reconstruction builds an immutable generation from validated records, then publishes it at a tick boundary. Parallel readers can share one generation. Caching requires generation, zone and query bounds in the key because insertions can change nearest results. Invalidate on generation changes first and measure before adopting per-cell invalidation.

Collision authority stays with Unreal Chaos scene queries. Use offline candidates for interest filtering, fixtures or debugging and verify false negatives against a native query only when comparing equivalent shapes. The first grid models points. [Teschner et al., spatial hashing](https://cgl.ethz.ch/Downloads/Publications/Papers/2003/Tes03/Tes03.pdf) · [Pinned sources](REPOSITORY_DISCOVERY.md)
