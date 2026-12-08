# MetaHuman integration

Begin with asset discovery and class inspection through the existing Unreal Antigravity Bridge. Confirm the project and asset class. Record the source engine version, DNA format when identifiable, skeletal mesh and skeleton references, and whether a facial rig is present. Missing format or version evidence leaves compatibility unresolved.

For offline evaluation, the [OpenRigLogic 5.8 reference](https://github.com/EpicGames/OpenRigLogic/tree/d3d329bbd6992ac38adc1c1b24203ceb998f75c0) is the selected source. Its libraries cover DNA reading and writing and rig evaluation with C++ and optional Python bindings. The wrapper build requires SWIG and Python development headers. SDK use is currently a design for read-only evaluation. No wrapper or engine integration has been built or validated here.

The [legacy DNA Calibration reference](https://github.com/EpicGames/MetaHuman-DNA-Calibration/tree/8297ff1bd6f1692a6e221aa8395a66486e5a53c9) documents support for characters created in UE 5.5 and earlier, prebuilt Python 3.7 and 3.9 bindings, and Maya 2022 and 2023. Do not route UE 5.8 character data to those bindings.

SDK asset mutation, customization, creation, DNA writing, and saving remain unavailable until the actual bridge operations and authorization and persistence checks have been tested.

An existing local MetaHuman MCP checkout documents read-only tools for DNA discovery, format inspection and structural validation. The SDK has not registered that server. Reuse its reviewed parser only after checking exact format coverage and verifying fixture results. An inspection result does not establish semantic rig compatibility.
