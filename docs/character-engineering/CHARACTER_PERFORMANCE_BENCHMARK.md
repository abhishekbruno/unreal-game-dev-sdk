# Character Performance & Hardware Budget Benchmark

## Verified Hardware Target (`uesdk gpu inspect`)

- **GPU**: NVIDIA GeForce RTX 2050 (`4096 MB` dedicated VRAM, Ampere SM6, driver `32.0.16.2147 / NVIDIA 621.47`)
- **CPU**: 11th Gen Intel(R) Core(TM) i5-11400H @ 2.70 GHz (`6` physical / `12` logical cores)
- **System RAM**: `16,105 MB`
- **Engine**: Unreal Engine `5.8.4` (`++UE5+Release-5.8-CL-58902052`)

## Hardware-Aware Character Quality Profiles (`uesdk character profiles --vram-mb 4096`)

| Profile | Max LOD0 MetaHumans | Forced Min LOD | RigLogic Max Joints | Groom Mode | Cloth Sim | PoseSearch DB Cap | Est. VRAM (MB) | RTX 2050 Note |
|---|---|---|---|---|---|---|---|---|
| `eco` | 0 | 2 | 120 | `cards_low` | `false` | 32 MB | 450 MB | Headroom safe |
| `balanced` | 1 | 1 | 280 | `cards_medium` | `true` | 96 MB | 950 MB | Recommended 1080p default |
| `high` | 1 | 0 | 512 | `cards_high` | `true` | 160 MB | 1,550 MB | Downgraded from strands to fit 4096 MB |
| `cinematic` | 2 | 0 | 800 | `strands_full` | `true` | 256 MB | 3,950 MB | Triggers 4 GB VRAM warning; Sequencer/MRQ only |

## Measured Headless Engine Execution Telemetry (`CharacterRealismLab`)

- **UE 5.8.4 Session 1 (FBX Import + Map Build/Save)**: `PeakPhysMemoryMB = 1602 MB`, `PeakVirtMemoryMB = 1394 MB`, Exit Code `0` (`0` errors).
- **UE 5.8.4 Session 2 (Fresh Reopen Persistence Verification)**: `PeakPhysMemoryMB = 1634 MB`, `PeakVirtMemoryMB = 1421 MB`, Commandlet Duration `0.26s`, Exit Code `0` (`0` errors).

## Viewport PIE Measurement Status

Live 1080p windowed PIE GPU/Game/Render-thread FPS curves require an interactive GPU viewport session and are NOT fabricated from headless commandlet runs; 1080p PIE capture remains `PENDING_INTERACTIVE_PIE_CAPTURE`.
