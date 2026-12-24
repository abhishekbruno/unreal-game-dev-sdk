# Kernel resource review

The authorized Drive folder returned 67 entries. The local vault has 69 archives and 67 recorded unique hashes, including the previously acquired Random123 and RecastNavigation pins. No Drive listing required a new download. No new repository archive or dependency was acquired. The selected kernel uses source already in the vault and public algorithm or engine documentation.

| Vault source | Revision | License | Use |
| --- | --- | --- | --- |
| Random123 | `9545ff6413f258be2f04c1d319d99aaef7521150` | BSD-3-Clause | Philox4x32 and known-answer vectors |
| RecastNavigation | `9f4ce64458dfae86e1239c525ddc219c4e9e06f1` | Zlib | Tile cache, corridor, partial path and avoidance fixtures |
| Parry / Rapier | `b3c3584ce9be9bf6edb821fd7548b817087131ff` / `475caa3ff4646fd9a796b67d14116256f4962bc7` | Apache-2.0 | BVH pruning and fallback geometry queries |
| Flecs / EnTT | `3f1850fc6fa8e1b94bb79d5822c7307a1f83704e` / `ace774301958a876175cf65e6987f8c9a922788a` | MIT | Bounded stages, ordered observer delivery |
| SPUD / redb | `2473000c679256c485c00ec54893f1ab2160b4f6` / `7f4d3d907ccc53992e19bb06369f4a271dadc88a` | MIT / MIT OR Apache-2.0 | Durable identity and transaction boundaries |

Archive hashes are recorded in the [machine-readable kernel resource review](kernel-resource-review.json). The existing [source shortlist and scorecard](REPOSITORY_SCORECARD.md) includes rstar, nanoflann, Jolt, Rayon and Taskflow. The incremental discovery identified hierarchical spatial hashing as a useful outside comparison. Current synthetic point data supports a smaller change based on occupancy, bounded scanning and better result sorting. No additional repository was selected for acquisition.
