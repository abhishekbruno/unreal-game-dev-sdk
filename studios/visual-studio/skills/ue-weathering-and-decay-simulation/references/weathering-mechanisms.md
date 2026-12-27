# Weathering and decay mechanisms

## Driver hierarchy

1. **Water** (rain, splash, rising damp, leaks) carries salts/dirt, enables moss/lichen/rust, and drives freeze-thaw when it freezes.
2. **Geometry/orientation** decides capture: horizontal up-facing surfaces collect dirt/water/moss; vertical faces get streaks below ledges/sills/fasteners; undersides stay dry except leaks; edges/chipped corners fail first.
3. **Sun/UV and temperature cycling**: bleaches and cracks paint/wood/plastics on exposed faces; drives evaporation and freeze-thaw cycles. Shaded humid faces host moss/lichen; sun-baked faces may show efflorescence after wetting.
4. **Biological colonization**: algae/moss/lichen prefer persistent moisture, shade, porosity and moderate temperatures; start in joints/crevices and spread slowly. Not on dry sunlit smooth metal/glass except dust films.
5. **Time and maintenance**: abandonment removes repair; gutters fail, leaks increase, vegetation roots enter, windows break, debris accumulates, structure spalls.

## Material-specific signatures

| Material | Early | Moderate | Advanced |
| --- | --- | --- | --- |
| Concrete/plaster | Dirt wash, hairline cracks | Dark streaks, paint flaking, biological film in shade | Spalling exposing aggregate, exposed rebar rust stains, moss mats |
| Brick/masonry | Efflorescence, mortar joint erosion | Rising damp band, salt staining, algae | Missing mortar, spalled faces, plants in joints |
| Wood | Grey weathering, raised grain, darkening | Splits/checks, nail rust stains, rot at joints/ground | Board loss, sagging, fungi, moss on shaded faces |
| Steel/iron | Paint chalking, edge rust specks | Rust blooms at scratches/fasteners, streaking | Heavy flaking scale, perforation, structural section loss |
| Copper/zinc | Dull tarnish | Patina (verdigris) in wet areas | Runoff staining, full patina |
| Roofs | Debris, moss in valleys/shaded slopes | Missing tiles, standing water, vegetation | Structural sag/leaks, collapsed sections |

## Layer ordering

Substrate -> dirt/soiling -> moisture staining/efflorescence -> coating failure (paint/plaster) -> corrosion (metals) -> biological (algae/moss/lichen) -> structural damage (cracks/spalls/warping). Each has its own thresholds and masks; layering them uniformly by one global "age" scalar looks like a texture blend and misses causality.

## Freeze-thaw

Water expands ~9% on freezing; repeated cycles in saturated pores/cracks propagate cracks and spall edges. Requires saturation + temperature crossing 0 C + cycles; dry warm climates barely spall. Typical game range: 0-500 cycles across centuries; concentrate on exposed edges, joints, splash zones.

## Moss/lichen gating

Approximate colonization potential `P = moisture * shade * age * substrate_porosity`; thresholded with noise and creep from crevices/edges. Reduce on rain-washed vertical faces and direct sun. Colour: desaturated green/olive/grey-green; never neon. Lichen: circular/patchy crustose or foliose patterns on stone/bark.

## Implementation guidance

- Pack 4 masks in one RGBA texture/RVT: R stain/rust, G moss/lichen, B paint/dirt, A crack/spall.
- Use `DecayAge` or material scalar driven per-zone/actor; all LODs and material instances share the same state.
- Directional streaks need an object-space/world-space down vector and mask seeds below ledges; noise along flow direction.
