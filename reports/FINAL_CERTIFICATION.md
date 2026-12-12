# SDK certification

Certification remains open. This report records tests exercised in the SDK workspace.

| Check | Result |
| --- | --- |
| Inventory, package and workspace installation tests | 21 passed, 0 failed |
| Antigravity strict plugin validation | 7 packages passed |
| Registry | 122 knowledge-only, 4 partially verified, and 2 verified read-only capabilities |
| Bridge connectivity and project identity | Passed in SDK disposable UE 5.8.4 project |
| Native catalog and active level discovery | Passed |
| Scene actor write and reconciliation | Placed cube, verified transform and saved map after guarded review; persistence verified after reopen |
| Native asset creation and persistence | Material instance created, Color reconciled, save confirmed, package verified on disk |
| PIE smoke test | Clean startup and shutdown on the disposable untitled map. No gameplay acceptance signals. |
| Blueprint creation and compilation | Guarded command reported SUCCESS and saved one Actor Blueprint. Editor readback passed and its 25,427-byte package was verified on disk. |
| Playable prototypes | Pending runtime gameplay evidence |
| Blender import | Skipped because Blender was not detected in the locations checked |

Run `python -m unittest discover -s tests -v` and `python sdk.py validate --agy <agy.exe>` for reproducible local checks. See [bridge results](BRIDGE_INTEGRATION_MATRIX.md) for live evidence.

## Bridge checkout regressions

The separate bridge checkout was tested as found, including local changes already present. Of 47 selected Blueprint, game-spec, operator-review and playtest tests, 44 passed and 3 failed. The failures were in the game-spec suite: an unlock diagnostic did not match the expected text, a fixture passed an unsupported session_id argument to OperatorReview, and an orchestrator result did not contain the expected dependencies key. These are separate from the SDK regression count. The checkout and installed bridge were left unchanged.

The bounded PIE smoke check used the current untitled map after restarting the disposable editor. Its clean startup and shutdown do not verify any saved-map gameplay, interaction, or Blueprint event.

After the PIE smoke test, the disposable editor still had a loopback listener, but the installed gateway returned JSON-RPC -32000 at initialization. A separate connection check using the bridge checkout reproduced an MCP initialize timeout. No Blueprint write was dispatched.

After restarting the disposable editor, the existing bridge checkout created and compiled /Game/AntigravityBridgeTests/Blueprints/BP_SDK_Certification with a BeginPlay log graph. It reported a clean saved asset and verified editor readback. The package was independently verified on disk. The Blueprint was subsequently placed and executed in PIE as described below.

## Blueprint runtime test

The operator-approved plan placed SDK_Blueprint_Runtime_Fixture and saved the SDK certification map. The bridge verified persistence after reopening it. A five-second bounded PIE check then matched the exact Blueprint BeginPlay signal once, detected zero runtime errors, and verified shutdown. This verifies the fixture runtime path. Gameplay controls, user interaction, NPCs, HUD and telekinesis are outside this test.

## Vertical-slice asset certification

The offline GameSpec run validated three Blueprint specs, a 17-operation arena proposal and a 15-operation HUD proposal. The guarded live batch compiled and read back /Game/SDKVerticalSlice/Blueprints/AC_Health. Its 123,842-byte package was verified on disk.

BP_EnergyCore stopped at component verification. Unreal returned a full BodyInstance struct containing the requested collision fields, while the bridge compared it against the two-field input as a complete object. The bridge reported a dirty asset, no completed save and an uncertain write outcome. BP_ExitDoor was not dispatched in that batch.

The bridge verifier fix is isolated on a local branch at 6dc45b1. The bridge suite passed 362 tests, including acceptance of matching struct fields and rejection of changed fields. A subsequent live read verified both collision fields on the existing BP_EnergyCore without dispatching another write. The asset is still dirty. Its complete Blueprint graph, final save, and gameplay remain unverified.

Recovery continued without recreating the collectible. Readback verified the component properties, variables, functions, dispatchers and expected EventActorBeginOverlap event. A targeted recompile returned no tool error. The existing bridge package guard saved only BP_EnergyCore, verified its clean state, and the SDK confirmed a 61,881-byte package on disk. This verifies editor readback and persistence, with behavior still pending PIE.
The exit-door Actor Blueprint compiled and passed editor readback. Its 113,129-byte package was verified on disk after the initial save. The health and door packages became dirty after authoring and were saved individually through the bridge guard. Native world telemetry then reported a clean area for map bootstrap.
The operator-approved SentinelArena bootstrap created and opened /Game/SDKVerticalSlice/Maps/SentinelArena. The 49,114-byte map was verified on disk before arena assembly.
The first arena proposal journal advanced through 13 operations before it reported unavailable world-state telemetry. After reopening the saved map, seven of eight planned arena actor labels were present. Sentinel_HazardZone was absent. A follow-up proposal covers only the missing hazard and the gameplay fixtures.

The operator-approved recovery completed all six steps: three energy cores, one exit door, the missing hazard, and the exact map save. The bridge reported persistence verified after reopening. A fresh HUD preflight subsequently found the arena map dirty and blocked before review. The bridge's dirty-level workflow was opened for an explicit save decision.
After the operator saved the dirty arena, the approved HUD plan completed 15 of 15 operations. The Widget Blueprint was created, compiled and saved with its widget tree. Its 34,589-byte package was independently verified on disk. HUD instantiation and gameplay data binding remain unverified.

The saved SentinelArena map completed a bounded PIE run with clean startup and shutdown. The run produced zero runtime errors, warnings or gameplay signals. This is a smoke test. Player possession and input, pickup overlap, hazard damage, door unlocking, HUD binding, NPC behavior and telekinesis still need interactive acceptance.


The installed Third Person template and its shared input, character and prototyping packages were staged locally in the disposable project. The arena loaded BP_ThirdPersonGameMode_C using session-only configuration. In an interactive PIE session, the visible template pawn moved left relative to the arena obstacles and jumped in response to Space. The follow camera tracked the pawn. The bounded session stopped with no reported runtime errors. Independent mouse-look and gameplay interactions remain unverified.

## Pickup runtime diagnostic

A clean SentinelArena PIE session placed the Third Person pawn at the first core's X/Y location. Live readback confirmed the pawn was at Z 92.15 and the core at Z 100 with a 90-unit trigger. The core remained visible, IsCollected stayed false and no exact pickup signal appeared. Both the core trigger and player capsule reported overlap generation enabled. This spawn-inside test did not establish whether crossing the trigger after BeginPlay works.

The SDK pickup test now starts the pawn above the trigger so it can enter after BeginPlay. Its preflight refuses an existing PIE session. A separate live PIE session was detected before that test could be run, and no stop was dispatched against it.

After reopening SentinelArena, the revised bounded test started the Third Person pawn above and outside the core sphere. Entering the trigger after BeginPlay yielded exactly one UAB_COLLECTIBLE_PICKED event, IsCollected was true, and the core was hidden. The bridge confirmed PIE stopped and recorded zero runtime errors. This verifies the fixture's pickup behavior. It does not verify scoring, inventory updates, HUD binding, or door progress.

## Pickup score and live HUD

The original SDKPickupHUD runtime fixture was built and installed only in the disposable project. A clean SentinelArena PIE session mounted the fixture, created its HUD and logged score zero with Cores: 0 / 3. The exact pickup event fired once. Live readback then reported PlayerState score 1 and CoresText returned Cores: 1 / 3. The core was collected and hidden, and PIE stopped with zero reported runtime errors. The portable packaged target compilation initially needed an explicit Package.h include, after which the Win64 Development game target compiled successfully. The runtime result is from the editor build.

## Hazard damage and live health HUD

The updated editor fixture was built, backed up and installed in the disposable project. The controlled PIE test landed the player on the saved hazard. The existing AC_Health Blueprint and instantiated HUD read back 100, 65, 30 and 0 in sequence, with exactly one UAB_HEALTH_DEPLETED message. The session stopped with no runtime errors. A subsequent run also passed the existing pickup, score and live HUD checks. Exit logic and interactive loss/restart behavior remain separate acceptance tests.

## Exit gating

The installed exit fixture passed the bounded scripted PIE scenario. At zero cores the door remained closed. Three real overlap events advanced score and the HUD to three. The next interaction opened the existing door Blueprint and read back STATE: WON from the instantiated HUD. The bridge verified clean shutdown with zero runtime errors. The scenario exercises the same interaction path as the E input binding. It does not certify a physical key press, restart, NPC behavior, or telekinesis.

## Post-win restart

The installed fixture won the arena, ran the restart handler, and verified score and the live count returned from 3 to 0, a visible uncollected pickup, a closed locked exit, and STATE: PLAYING. PIE stopped with zero runtime errors. Physical R input and a restart after depletion remain unverified.

## NPC patrol

The installed Sentinel NPC reached both patrol waypoints and began a second lap in PIE. The pickup signal and score HUD were also observed in the same run. PIE shut down with zero runtime errors.

## Telekinesis and physics collision

The installed fixture rejected an out-of-range grab, selected the physics-enabled cube with a visibility trace, moved it with the physics handle, and released it. The scripted throw staged the cube below the wall top before re-grabbing it. Applying the same throw handler used by manual gameplay produced a physics hit notification from the west arena wall. PIE stopped cleanly with zero runtime errors. The pickup score HUD also passed in the same run. Physical Q and F input and visual inspection of the held-object indicator remain unverified.
