# Capability matrix

| Capability | Entry point | Maturity |
| --- | --- | --- |
| World checkpoint validation and normalization | `world_state_validate` | L4, offline |
| State delta generation | `world_state_delta` | L4, offline |
| Delta reconstruction with base and target integrity checks | `world_state_restore` | L4, offline |
| SQLite checkpoint publication and bounded zlib restore | Python template | L4, offline component fixture |
| LZ4/Zstandard codec comparison | Local benchmark script | L4, synthetic round trips |
| Native capture, scheduler integration, streaming restoration | Unreal workflows | L2, live verification pending |

The V2 registry uses `NATIVE_RUST` and `OFFLINE_VERIFIED` for the three MCP tools. L0 means discovered, L1 documented, L2 actionable, L3 executable, L4 component verified, and L5 live Unreal certified.
