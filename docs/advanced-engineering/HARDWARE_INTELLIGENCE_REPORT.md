# Hardware intelligence

Observed environment is Intel Core i5-11400H, 6 cores/12 logical processors, approximately 16 GB RAM, NVIDIA RTX 2050 and driver 621.47. NVIDIA's tool reported 4096 MiB nominal dedicated VRAM. DXGI gave 4,154,458,112 bytes of dedicated adapter memory. These values describe different reporting interfaces and are not an available-memory guarantee. NVIDIA reported an idle sample of 0 MiB used. The SDK did not use that sample as a live allocation budget.

The new policy consumes chronological measured samples, validates fields and uses RAM/VRAM and CPU/GPU pressure with cooldown and recovery hysteresis. It returns bounded worker, tick-rate, batch, geometry detail, texture, resolution, streaming, crowd, physics, and shader controls. The existing rendering and simulation profiles retain high-quality and cinematic choices. Dynamic recommendations are advisory. No live Unreal controller, integrated thermal/power collector, or device-specific certification is included.
