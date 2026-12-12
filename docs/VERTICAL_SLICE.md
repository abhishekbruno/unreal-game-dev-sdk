# Disposable vertical slice

Run `python scripts/plan_vertical_slice.py --bridge <trusted-bridge-checkout> --engine <engine-root>` to validate the existing bridge GameSpec and inspect the proposed operations without connecting to Unreal.

The draft arena currently covers geometry, a health component, a collectible, an exit actor, and a HUD proposal. It still needs player controls, an NPC, an interaction loop, and evidence that physics and HUD behavior work in PIE. A saved Blueprint or widget is only one prerequisite.

Once the SDK-owned certification editor is on its loopback listener, `review_vertical_slice.py` exposes three separate operator-reviewed steps: map bootstrap, arena geometry and HUD. Each requires approval in the bridge window. It binds to the disposable SDK project and its named map. The guarded authoring and PIE workflows remain separate from these scene proposals.

If arena geometry was saved during an interrupted proposal, reopen the named map and inspect actor labels before retrying. The `finish-arena` step is for the observed recovery case in which the prior journal stopped before spawning the hazard and the other seven arena labels survived. It requires the hazard label to be absent and proposes the missing hazard plus the saved collectible and door fixtures.

## Playable acceptance

The arena and Widget Blueprint are assembled and saved. The bounded PIE smoke run confirmed the saved arena starts and stops cleanly. A playable build still needs the following end-to-end checks.

| Behavior | Required runtime evidence |
| --- | --- |
| Player movement and camera | Possess the intended pawn, move, turn and jump. Verify actor transform and camera response. |
| Pickups | Overlap a core. Check that it disappears once and increments the player count once. |
| Damage | Enter and leave the hazard. Verify health decreases only while overlapping and depletion transitions to the lost state. |
| Exit | Verify interaction fails before the target count and opens the exit after all cores are collected. |
| HUD | Check that the active player sees the widget and its count, health, and status follow gameplay. |
| NPC and physics | Observe a simple NPC behavior and a collision or physics interaction that affects play. |

The engine installation includes a Third Person Blueprint template. It requires shared input and character content. Use the installed template workflow to obtain the complete dependency set before binding its player or game mode to the arena.

The disposable arena now has a verified player input baseline. The SDK can stage the installed engine packages locally with `python scripts/stage_third_person_fixture.py --engine <engine-root> --stage` while the disposable editor is closed. The reviewed playtest used a session-only game mode override. In PIE, left movement and jump were visually confirmed. Collectible, hazard, door and HUD wiring remain separate acceptance steps.

## Pickup score and HUD fixture

The source under `fixtures/SDKPickupHUD` is a runtime playtest fixture for the saved SentinelArena and its existing energy-core and HUD assets. The fixture adds the existing widget to the local player's viewport, uses the three cores' collected flags to derive score, and updates CoresText from the same count. It runs only in PIE on the named map. No engine template assets or binaries are distributed here.

Build with the installed Unreal Engine's RunUAT BuildPlugin command for Win64. Use `fixtures/SDKPickupHUD/SDKPickupHUD.uplugin` as the plugin and `.local/Build/SDKPickupHUD` as the output package. With the disposable editor closed, run `python scripts/install_pickup_hud_fixture.py --engine <engine-root>` to install it. The installer checks the build ID, preserves an existing destination, and backs up the disposable project descriptor.

Start SentinelArena with the Third Person game mode and run `scripts/verify_pickup_runtime.py` with `--require-score-hud`. The check requires one pickup and an exact score and widget sequence from zero to one, with clean PIE shutdown.

The installed runtime fixture also checks the saved hazard and exit. Use `--hazard` on the runtime verifier for the health and depletion sequence. For the exit regression, launch through `scripts/launch_arena_fixture.py` with `--door-test`, then run the verifier with `--exit`. The disposable scripted scenario crosses the real pickup triggers and tests the exit interaction path before and after collecting all three cores. Launch without `--door-test` for normal gameplay.

Press **R** to restart in the disposable arena. To reproduce the automated post-win check, launch with `--restart-test` and run the verifier with `--restart`.

Use `--patrol` on the verifier to observe the Sentinel NPC patrol in normal PIE. The verifier requires arrivals at both ends of its route and a clean stop.

## Telekinesis controls

Aim at the movable cube on the southwest side of the arena. Press **Q** to grab it within range. Move the camera to reposition the cube, press **Q** again to release it, or press **F** to throw it. A cyan line marks the held cube. The fixture releases the cube if it moves beyond grab range.

For the scripted physics check, launch with `--physics-test` and run the verifier with `--telekinesis`. The verifier reads the ordered events for range rejection, grab, movement, release, re-grab, throw, and collision with the arena wall.
