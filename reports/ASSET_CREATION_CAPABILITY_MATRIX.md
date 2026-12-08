# Asset creation capability matrix

| Operation | Disposable-project evidence | Status |
| --- | --- | --- |
| Create asset | Created a material instance from an engine material | Verified for fixture |
| Import asset | No guarded file import was exercised | Unverified |
| Modify asset | Reconciled exact material Color vector | Verified for fixture |
| Place actor | Placed an engine static mesh cube and verified its label | Verified for fixture |
| Modify actor | Reconciled exact cube transform | Verified for fixture |
| Save asset | Saved the material instance, checked dirty state and verified its file | Verified for fixture |
| Save level | Saved the disposable map and reopened it to check persistence | Verified for fixture |
| Validate asset | Checked identity, label, Color, transform and persistence as applicable | Partial |

Geometry generation, import integrity, skeleton compatibility and general material assignment remain to be tested. See the [asset validation contract](../docs/ASSET_CREATION.md).
The SDK generated and validated an original 1,880-byte GLB fixture. Its structure was tested locally. Unreal import was not exercised because the installed bridge does not expose a guarded mesh import workflow.
