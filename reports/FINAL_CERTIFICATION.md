# SDK certification

Certification remains open. This report records tests exercised in the SDK workspace.

| Check | Result |
| --- | --- |
| Inventory, package and workspace installation tests | 17 passed, 0 failed |
| Antigravity strict plugin validation | 7 packages passed |
| Registry | 123 knowledge-only, 3 partially verified, and 2 verified read-only capabilities |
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
