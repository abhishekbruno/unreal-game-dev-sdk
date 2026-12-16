# Adaptive Hysteresis Loop

1. Sample native FPS, GPU ms, thread ms, and VRAM.
2. Hold if within `+/-3 FPS` deadband.
3. Adjust screen percentage -> volumetric fog -> shadow/pool cleanly with checkpointing.
