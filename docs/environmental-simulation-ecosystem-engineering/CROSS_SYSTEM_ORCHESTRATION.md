# Cross-system orchestration

Publish a fixed-tick environmental snapshot with a region and cell ID, seed, temperature, wind, precipitation rate, surface storage and season. The authority owns durable state. Presentation interpolates between snapshots and regenerates transient effects after reload.

| Scenario | Handoff and acceptance |
| --- | --- |
| Rainstorm | Regional weather to clouds, lighting, gusts and rain, then runoff, traction and drying. Verify event order and water storage. |
| Forest | Terrain masks to soil and habitat rules, PCG realization and seasonal response. Verify stable IDs, clone seed parity and recovery. |
| Snow | Temperature bands to accumulation, compression and melt runoff. Verify hysteresis and bounded storage. |
| River | Offline catchment and erosion masks to Water, flood state and riparian vegetation. Check borders and checkpoint reconstruction. |
| Urban | Roof occlusion to drains and ponding masks, window shaders and road traction. Verify outlet and shelter behavior independently. |

Keep local stream boundaries stable and reconstruct derived state using existing world checkpoint and replay capabilities.
