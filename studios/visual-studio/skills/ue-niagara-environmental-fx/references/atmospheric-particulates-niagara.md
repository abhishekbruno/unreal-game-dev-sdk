# UE 5.8 Niagara Environmental FX Reference (Original)

Verified against `D:\UE_5.8\Engine\Plugins\FX\Niagara\Source\Niagara\Public\NiagaraComponent.h` and live `NiagaraToolsets` MCP server:

- **MCP Integration Available:** `NiagaraToolsets.NiagaraToolset_Info`, `NiagaraToolset_Component`, `NiagaraToolset_System`, `NiagaraToolset_Assets`.
- **Safe Particle Budgets (RTX 2050 4 GB VRAM @ 1080p):**
  - Interior dust motes: `250–600` GPU sprites, opacity `0.06–0.14`, additive/translucent fade.
  - Localized turbine/pipe steam vent: `80–220` soft sprites, paired with `ALocalFogVolume`.
  - Rain sheet curtain (`RainStorm` weather state): `2,000–3,500` GPU ribbon/velocity-aligned sprites anchored in a bounded `12m x 12m x 8m` box around the player camera.
- **Free Native Alternative:** Replaces paid Ultra Dynamic Weather precipitation blueprints with pure UE 5.8 Niagara + `ALocalFogVolume`.
