# Physics verification

The disposable UE 5.8.4 headless commandlet reported `ARC03_NATIVE_COLLISION_CONFIGURATION profile=BlockAll extent_x=50 cm` after setting the collision profile and calling the CCD setter. The successful commandlet ended with zero errors and warnings. CCD state was not asserted by that receipt. A separate line trace returned `None` and did not meet the hit assertion. Runtime collision behavior remains pending.

The six MCP operations are tested offline. They handle synthetic game data and return analysis or preview documents. Chaos and GPU results are outside the SDK's deterministic boundary.

For the Windows RTX 2050 4 GB / 16 GB RAM target, begin a disposable profile with a conservative fixture such as 32 active fragments and compare 16/32/64. Start from project constraint iteration defaults, then vary one setting per capture. Use built-in collision proxies and transitions to sleeping, cached or cosmetic debris. Reduce Niagara grid dimensions or emission independently of gameplay physics. Capture p95 frame time, physics CPU time, active bodies, peak RAM and GPU memory, and record collision/visual regressions. These are profiling proposals. No destruction workload benchmark was collected.
