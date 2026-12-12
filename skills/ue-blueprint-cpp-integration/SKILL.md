---
name: ue-blueprint-cpp-integration
description: "Design the contract between Unreal C++ classes and Blueprints or diagnose reflection and compilation problems."
---

# Ue Blueprint Cpp Integration

Keep authority and state ownership in the native class when appropriate, expose narrow reflected functions and properties, and inspect dependent Blueprint classes before changing names or signatures. Verify the module and editor build configuration, then compile dependent Blueprints and check a live call or default value. Confirm reflection changes in a clean editor session when hot reload cannot validate them.
