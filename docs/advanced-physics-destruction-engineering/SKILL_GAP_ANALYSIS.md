# Gaps and fallback paths

| Domain | SDK workflow | Open verification |
| --- | --- | --- |
| Structural effects and fracture | Authored in-game phases, Geometry Collections, cosmetic debris budget | Native asset fixture and playback |
| Rubber, cloth and Flesh | Select the native representation and validate contacts in isolation | Animated contact and GPU cost |
| Mud, snow and sand | Bounded surface stamps, material response and persistence | Streaming seams, memory and replication |
| Fluid | Water buoyancy and authoritative gameplay state with Niagara cues | Native buoyancy and GPU capture |
| Vehicles and constraints | Controlled native test course, contact and drift capture | Suspension/tire tuning and jitter profile |
| Replication | Two-client authority, correction and late-join checks | Networked PIE and packet-loss runs |

[PBD](https://matthias-research.github.io/pages/publications/posBasedDyn.pdf), [XPBD](https://matthias-research.github.io/pages/publications/XPBD.pdf) and the [MPM research implementation](https://github.com/yuanming-hu/taichi_mpm) provide background for selecting workflows and tests. The SDK executes its bounded offline checks and leaves gameplay simulation to Unreal.
