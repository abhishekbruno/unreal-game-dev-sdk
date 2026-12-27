# Wildfire, disturbance and recovery workflow

1. **Cell schema**: align cells to PCG/World Partition or nested hierarchy; define per-cell baseline (fuel/vegetation class, moisture, slope, seed-source flag). Define persisted sparse state and stable IDs.
2. **Offline model check**: run `python templates/cellular_spread.py --self-test`; validate `templates/disturbance-event.json` shape. Test wind elongation, non-fuel barriers, severity ledger, deterministic digest.
3. **Event trigger**: register event with origin(s), type (fire/flood/blowdown/drought/logging), intensity, weather snapshot (wind/humidity/temp/precip), seed. Keep event metadata + RNG seeds persisted.
4. **Spread simulation**: fixed low-frequency tick (e.g., 0.2-2 Hz or accelerated game time). Update active front cells: compute directional rate from fuel/moisture/wind/slope, progress to burning/residence, accumulate severity, spread to neighbours with stochastic threshold, allow limited spotting. Stop at barriers; cap active cells per tick.
5. **Severity -> post-disturbance state**: assign surviving/snag/bare fractions, ash/charcoal mask, soil changes, flood deposits. Trigger PCG regeneration for affected cells (time-sliced, capped) with updated params; update RVT/material burn scar; add snag meshes; spawn Niagara front FX for active cells only.
6. **Recovery**: advance per-cell stage/progress using logistic/phase curves with moisture/climate/seed modifiers; update species mix/density; request incremental PCG/instance swaps when stages cross thresholds. Time-slice work across frames.
7. **Persistence**: save sparse cell deltas + event metadata + RNG seeds; on reload/stream-in reconstruct visuals from state + deterministic functions. Test return visits after in-game years.
8. **Visual capture**: before/during/after/recovery + aerial overview; inspect wind-aligned burn patterns, unburned islands, severity variation, snags, pioneer regrowth, scars, water/erosion response.
9. **Performance**: measure tick cost, PCG regen spikes, Niagara cost, VRAM; adjust cell size, active caps, update rate, regeneration budget.
