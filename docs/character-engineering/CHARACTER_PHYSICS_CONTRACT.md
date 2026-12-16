# Character Physics, Locomotion Bounds & Terrain Contract

## Validated Humanoid Contract (`uesdk character physics-check`)

`validate_character_physics` in `crates/sdk-assets/src/character.rs` enforces physical consistency between skeletal anatomy, terrain obstacles, and `4096 MB` VRAM simulation limits:

- **Standing Humanoid Proportion**: `character_height_cm = 176.0 cm`, `capsule_half_height_cm = 88.0 cm`, `capsule_radius_cm = 34.0 cm`.
- **Stair & Curbs (`CharacterRealismLabMap`)**: Tested against `max_step_height_cm = 35.0 cm` (compatible with 20 cm staircase steps `Lab_Stair_1`..`4` and 16 cm `Lab_UnevenStep_Low`).
- **Slope Adaptation**: `walkable_floor_angle_deg = 44.0 deg` (compatible with `Lab_Slope_15Deg` 15-degree test ramp).
- **Articulated Ragdoll**: Checks `ragdoll_body_count >= 10` (`16` configured in contract); note headless Interchange FBX import in UE 5.8.4 `CharacterRealismLab` reported `physics_asset_verified: false` (explicitly logged for interactive PhysicsAsset authoring).
- **Groom & Cloth Guard (`RTX 2050 4096 MB`)**: `groom_strands_enabled = true` on `<= 4096 MB` VRAM emits an automatic performance warning advising card-based hair (`forced_min_lod >= 1`) and `cloth_sim_enabled` capped per hardware profile.
