# Material Intelligence Architecture (SDK V2.2)

## Purpose
Eliminate plastic, uniformly smooth blockout surfaces in **Visual Studio** through physically accurate PBR calibration, procedural surface imperfections, and layered surface depth.

## Material Pipeline
1. **Master Material Library:** Reusable parameter-driven master materials covering painted metal, brushed steel, rusted steel, aluminum, concrete, asphalt, brick, wood, glass, plastic, rubber, fabric, stone, soil, mud, water, vegetation, and ceramic surfaces.
2. **Texture Packing & Determinism:** Standard ORM channel packing (`R = Ambient Occlusion`, `G = Roughness`, `B = Metallic`) paired with tangent-space `Normal` and sRGB `Albedo` textures generated via deterministic local utilities or UE procedural nodes.
3. **Surface Imperfection Rules:**
   - **Roughness & Metallic Bounds:** Dielectrics stay near `0.0` metallic (`0.0–0.05`) with physically plausible roughness (`0.35–0.92`); bare metals use `0.85–1.0` metallic with micro-scratched roughness (`0.18–0.50`); painted/coated metals modulate roughness across chipped wear masks.
   - **Contextual Wear:** High-traffic floors wear smooth/scuffed; machinery joints accumulate oil/grease; exterior metal develops weathering and edge wear; recessed corners collect grime/dust.
   - **Emissive Restraint:** Indicator strips and status panels remain restrained (`EmissiveStrength <= 2.5`) unless an explicit sci-fi/FX focal piece justifies higher luminance.
4. **Surface Depth Selection:** Normal + detail normal for close/mid range, bump/height/POM for masonry/grates/panels, world-aligned/triplanar mapping to eliminate UV stretching on architectural surfaces, and Nanite displacement only where target hardware and UE 5.8 settings support it.
5. **Rust Validation (`sdk-visual` / `uesdk materials validate`):** Validates material parameter specs against PBR physical sanity bounds, flags excessive emissive strength, zero-roughness mirrors on non-glass surfaces, and missing imperfection/normal inputs.
