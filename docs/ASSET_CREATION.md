# Asset creation

For each operation record the project identity, requested resource, expected class, package path and authorization. Resolve the operation against the live bridge catalog before execution.

| Operation | Required verification |
| --- | --- |
| Create asset | Package exists and object class matches the request |
| Import asset | Imported object exists with expected class and source format; verify scale, geometry and material slots |
| Modify asset | Read back the targeted properties on the exact object |
| Place actor | Verify actor identity, referenced asset and transform in the intended level |
| Modify actor | Read back the changed properties and transform |
| Save asset | Verify package dirty state and persistence after reload or on-disk inspection |
| Save level | Obtain explicit authorization, then verify the specific map package persisted |
| Validate asset | Check applicable dependencies, geometry, materials, collision and skeleton compatibility |

If an operation is interrupted, reconcile against the editor before repeating it. When the installed gateway cannot perform a requested operation, record the gap and retain its identity and authorization controls.
