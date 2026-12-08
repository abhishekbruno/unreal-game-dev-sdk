# SDK certification

Certification remains open. This report records tests exercised in the SDK workspace.

| Check | Result |
| --- | --- |
| Inventory, package and workspace installation tests | 13 passed, 0 failed |
| Antigravity strict plugin validation | 7 packages passed |
| Registry | 125 knowledge-only, 1 partially verified, and 2 verified read-only capabilities |
| Bridge connectivity and project identity | Passed in SDK disposable UE 5.8.4 project |
| Native catalog and active level discovery | Passed |
| Scene actor write and reconciliation | Placed cube, verified transform and saved map after guarded review; persistence verified after reopen |
| Native asset creation and persistence | Material instance created, Color reconciled, save confirmed, package verified on disk |
| PIE smoke test | Clean startup and shutdown on the disposable untitled map. No gameplay acceptance signals. |
| Blueprint compilation and playable prototypes | Pending |
| Blender import | Skipped because Blender was not detected in the locations checked |

Run `python -m unittest discover -s tests -v` and `python sdk.py validate --agy <agy.exe>` for reproducible local checks. See [bridge results](BRIDGE_INTEGRATION_MATRIX.md) for live evidence.
