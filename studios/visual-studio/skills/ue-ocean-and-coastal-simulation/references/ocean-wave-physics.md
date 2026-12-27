# Ocean wave physics reference

## Basic relations

- Deep-water dispersion: `omega^2 = g k`, `k = 2*pi/L`, phase speed `c = sqrt(g L / (2*pi))`, period `T = sqrt(2*pi*L/g)`. Example: L = 50 m -> T ~ 5.7 s, c ~ 8.8 m/s.
- Shallow-water dispersion: `omega^2 = g k tanh(k d)`. When d < L/20, speed approaches `sqrt(g d)`. Shoaling increases wave height as depth drops (energy flux conservation, ignoring breaking).
- Breaking: steepness `H/L` ~ 1/7 theoretical deep-water limit; in shallow water breakers occur around `H/d` ~ 0.6-0.8 depending on beach slope.
- Significant wave height `Hs = 4 sqrt(m0)` where `m0` is variance of surface elevation (integral of wave spectrum). `Hrms = 2 sqrt(2 m0)`. Single sinusoid amplitude A has Hs = 2A.
- Peak period `Tp` relates to peak frequency `fp = 1/Tp` and peak wavelength `Lp = g Tp^2 / (2*pi)` in deep water.
- Wind sea vs swell: wind sea shorter period, broader directional spread, steeper/choppier; swell longer period, narrow spread, smoother. Fully developed Pierson-Moskowitz: `Hs ~ 0.21 U^2 / g` roughly (U in m/s) and `Tp ~ 0.78 * 2*pi*U/g`; JONSWAP adds fetch-limited peak enhancement.

## Gerstner / trochoidal waves

- For component i: amplitude A_i, wavenumber vector k_i (direction D_i, magnitude 2*pi/L_i), angular frequency `omega_i = sqrt(g k_i tanh(k_i d))`, steepness `Q_i = steepness_i / (k_i A_i N)` (normalized so sum of Q_i k_i A_i <= 1).
- Surface position: `P = (x + sum Q_i A_i * khat_i * cos(phase), ..., z + sum A_i sin(phase))`; normal computed analytically for lighting.
- If total steepness approaches 1, crests loop/self-intersect ("sugar" artefacts). Keep total <= 0.8-0.9, lower wave count for real-time.

## Spectra and FFT

- FFT ocean synthesis: initial spectrum (e.g., Phillips/JONSWAP/Phillips with wind) -> complex amplitudes with deterministic random phases -> inverse FFT to height map; derivative spectra give normals/slope; optional choppiness (displacement). Screen-space grids or cascades handle large scales.
- Cost: 2-4 cascades x (256-512)^2 at 30-60 Hz can be heavy on integrated/laptop GPUs; for RTX 2050 prefer Gerstner for main ocean or a single modest cascade, and bake/detail textures.

## Foam

- Whitecaps: where crest steepness/Jacobian compression or vertical velocity exceeds threshold; foam coverage increases with wind/sea state (Beaufort > 3-4).
- Shoreline foam: where depth is shallow and wave run-up/backwash occurs; periodic wash-in/wash-out plus streaks. Foam decays over seconds; old foam drifts with surface velocity and breaks into streaks.
- Sea spray/wind-blown spume at high winds (Niagara, camera-near only).

## Buoyancy and queries

- Buoyancy samples water height/wave normal at hull points (e.g., 4-8 sample points); spring/damping constants set heave/roll/pitch. Use the same wave function/state for query and rendering.
- Units: UE uses cm; physics in m/s; convert explicitly (velocity * 100). Sea state interpolation needs 10-60 s smoothing for storm build/decay.

## Tide and coastal detail

- Astronomical tide typically 0.3-4 m range (site dependent); model as low-frequency water-level offset in the shared state. Runnels/reefs, depth-based colour/foam follow local bathymetry.
