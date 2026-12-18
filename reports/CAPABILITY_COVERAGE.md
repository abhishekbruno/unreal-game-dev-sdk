# Capability coverage

For current V2 world simulation coverage, see the [capability matrix](../docs/world-simulation-engineering/CAPABILITY_MATRIX.md). Three Rust MCP tools support offline validation, forward deltas and checkpoint reconstruction.

## Initial bridge fixture

The registry contains 122 requested capabilities at the knowledge-only stage and four partially verified capabilities: material instances, Blueprint generation, functional testing and third-person movement. Two additional project inspection capabilities passed read-only tests.

The material fixture verified creation, Color modification and on-disk persistence. The Blueprint fixture verified creation, compilation, readback, saving, actor placement, and an exact BeginPlay signal during bounded Play In Editor. Full interactive gameplay acceptance remains open.
