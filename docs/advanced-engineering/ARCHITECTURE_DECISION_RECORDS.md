# Advanced engineering architecture decisions

The incoming SDK snapshot had 173 skills, 269 capabilities and 56 Rust entries. The work adds seven offline MCP entry points. The independent computation stays in Rust, the guarded bridge handles identity and approval, and Unreal owns native objects and thread lifetimes.

| Decision | Implementation and scope |
| --- | --- |
| Parallel scheduling | Existing validated graph, bounded scoped workers, deterministic dependency and publication order. Read/write declarations split conflicting waves. Use the serial path on small jobs. No additional scheduling dependency. |
| Runtime transport | Versioned data-only context and checkpoint delta instead of in-process FFI. Guard project, world instance, generation, lifecycle and captured checkpoint. The SDK returns a candidate for the authorized owning thread. |
| Hardware control | Existing hardware discovery plus pressure policy for capture samples. Recommend limits without applying settings. |
| Compute | Shared integer heightfield calculation, Rust CPU fallback and isolated C++ D3D11 verification. Keep the CPU default for this measured workload. Evaluate native RDG for production Unreal-owned resources. |
| Asset and quality | Dimensioned procedural bevel fixture and mesh/material evidence checks. Keep artistic acceptance and native collision validation separate. |
| Optimization and repair | Compare matched captures and review exported inventory. Retention, rollback, or repair are proposals requiring separate review. |
| Bridge | A separate review branch adds an identity-verified discovery tool. It exposes ownership and the approval mode without arbitrary process execution or SDK tunneling. |

The pre-change local checkpoint is `.local/development-checkpoints/advanced-engineering-20261219T180057Z.zip`. CRC and file hashes were verified for 76 paths. Existing work and certification evidence remain in place. The [capability gaps](CAPABILITY_GAPS.json) distinguish implemented offline tools, editor evidence, standalone GPU measurements, existing native functionality, and missing verification.
