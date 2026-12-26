---
name: ue-landscape-and-foliage
description: "Plan Unreal landscape topology, terrain layers, and foliage density or collision."
---

# Ue Landscape And Foliage

Record landscape scale, dimensions, streaming layout and intended traversal range. Prototype one tile and foliage type before expanding. Verify density and cull ranges with a representative camera, then check collision, shading and streaming boundaries. Preserve imported sources and keep foliage and terrain mutations separate from level saves.

## ARC 04 environmental handoff

Author canopy, understory and ground cover as separate PCG layers. Verify cell seams and instance culling while keeping ecological state in ue-biome-ecosystem-engineering.
