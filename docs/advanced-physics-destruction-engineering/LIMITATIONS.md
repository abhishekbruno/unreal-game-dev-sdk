# Limitations

- L0 means unavailable or outside release scope. L1 means research-only. L2 means documented and installable guidance. L3 means automated offline execution or validation. L4 means bounded native fixture behavior observed. L5 means production gameplay acceptance.
- External engineering experiments are L1. Native authoring specialists are L2, and the six Rust MCP operations and SDK routing checks are L3. The isolated collision-profile readback is L4 for that configuration operation only. Live collision behavior, C++ templates, Chaos replication and gameplay acceptance are pending.
- There is no GPU or Chaos bitwise determinism guarantee. The offline solver approximations operate on authored game data. Native Chaos plugin integration is project-specific.
- AI model execution, production gameplay verification, and hardware performance certification were outside the verification scope. No production or Ironvale project was opened or changed.
