# Security review

The kernel enforces independent candidate, cell, result, event, dependency, transcript and reconstruction-work ceilings. Byte accounting bounds SDK-owned memory estimates. The MCP transport has already parsed parameters by the time document-size checks run, so a deployment-level request ceiling is still needed for an untrusted client. Offline navigation validation compares observations without accepting filesystem paths, engine endpoints or executable tasks. The installed bridge retains its operator-review controls.

Keep the existing SDK policy checks for loopback endpoints, project/process identity, filesystem access, guarded mutations and operator approval. The proposed offline query and planning entry points take data values rather than external file paths. Engine integration uses separately authorized workflows.

| Risk | Design response |
| --- | --- |
| Untrusted values, integer overflow or coordinates from the wrong frame | Strict schema, fixed frame and units, checked bounds, widened intermediate arithmetic and bounded serialization. |
| Oversize or adversarial spatial workload | Bound records, buckets, visited cells, exact tests, result bytes and total query batch work. Explicit resource-limit error preserves semantics. |
| Stale or duplicate events / replay | Validate world, tick, generation, kind, causal order and identity. Bound dedup windows and retain offsets for durable consumers. |
| Task amplification, deadlocks and worker misuse | Validate graph caps; collapse work into bounded nonblocking prerequisites, limit resources and use cooperative cancellation at barriers. |
| Mutation across threads or after world unload | Copy native values at authorized game-thread barriers, discard stale generations and apply only at a guarded native boundary. |
| False reproducibility claims | Record inputs, builds, policy and tolerances. Treat digests as integrity checks unless authenticated. |
| Research supply chain | Inspect public paths and local vault files read-only. Gate ZIP acquisition, license review and dependency choice before builds. |

No native integration, dependency security review or runtime load test was executed in this cycle.
