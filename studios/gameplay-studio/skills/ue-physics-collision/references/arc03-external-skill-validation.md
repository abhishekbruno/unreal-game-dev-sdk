# ARC 03 specialist validation

For tunneling in a game fixture, check the receiving body's query/physics collision mode, shape and profile before touching the timestep. Try one change at a time and compare a native capture with stable start/end conditions. Validate CCD support via the local PrimitiveComponent header and avoid asserting runtime collision from configuration readback alone.

This original SDK guidance applies to game content and disposable Unreal fixtures. See the [conversion and evidence report](https://github.com/abhishekbruno/unreal-game-dev-sdk/blob/main/docs/advanced-physics-destruction-engineering/ANTIGRAVITY_CONVERSION_REPORT.md) for reviewed sources, verified tool mappings and engine limitations.
