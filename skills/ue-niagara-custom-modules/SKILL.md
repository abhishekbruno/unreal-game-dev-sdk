---
name: ue-niagara-custom-modules
description: "Design or debug a Niagara module, parameter binding, execution stage, or emitter cost."
---

# Ue Niagara Custom Modules

Identify the emitter target, stage, parameter namespace and data interfaces first. Verify whether the behavior belongs in spawn, update or simulation stages and keep particle lifetime and bounds explicit. Compare visible output and particle counts with a fixed seed when possible. Validate GPU and CPU support separately; unsupported bridge editing remains a design task.
