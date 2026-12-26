# Constraint and Mechanism Principles

## What a constraint is

A constraint removes degrees of freedom between two bodies (or enforces a relationship): fixed = all 6 DOF removed; hinge = 5; ball = 3 (rotation free); prismatic = 5 (one translation free). Solvers enforce constraints iteratively — each iteration moves bodies slightly toward satisfying them. Consequences:

- **Stiffness is really iterations:** a "stiff" constraint is one that converges within the solver's iteration budget. Too stiff for the budget → spongy/jittery.
- **Breaking constraints** = removing the constraint when force/torque/strain exceeds a threshold — the hook for destructible joints.
- **Drives** are constraints with a target: position drive (move to target), velocity drive (motor), force drive (spring-like). Mode choice changes feel dramatically.

## Explicit vs implicit (why things explode)

Soft constraints modelled as springs integrate explicitly: stable only while `dt·ω < 2`, `ω = sqrt(k/μ)`. Iterative constraint solvers (Chaos/PhysX-style) are unconditionally stable in principle but converge slowly for stiff/heavy-lopped systems. Practical rules:

- Keep connected mass ratios ≤ 10:1 (kernel warning threshold); above that, convergence degrades visibly.
- Stiff constraints (high k, light bodies) → more iterations or substeps; the kernel computes the minimum substep count for `dt·ω ≤ 0.8`.
- Damping: ζ ≈ 0.3–0.7 for mechanisms (kills jitter without killing motion); ζ < 0.05 → visible ringing.

## Rope/cable physics (what makes a rope feel right)

1. **Inextensibility:** distance constraints between segments, stiff but not infinitely stiff (slight stretch reads as "taut").
2. **Bending compliance:** real ropes resist bending slightly; pure point-chain ropes look like wires. Add weak angular/bending constraints or increase segment collision radius.
3. **Self/world collision:** ropes that pass through geometry look broken; enable segment collision (costly) or use collision-aware solver settings.
4. **Mass distribution:** uniform segment mass; heavy ends (hooks) at the tip, not distributed.
5. **Damping:** rope oscillation dies fast (internal friction); add per-segment damping or velocity damping.

XPBD distance constraints (compliance-based) give substep-independent stretch — the PositionBasedDynamics reference pattern — and are the right choice when rope feel is core.

## Mechanism design patterns

- **Powered (motors):** velocity drive for constant-speed mechanisms (conveyor, elevator), force drive for torque-limited (winch that can stall/overload), position drive for precise placement (piston).
- **Passive (limits + gravity):** seesaws, counterweights, swinging bridges — limits define the workspace, gravity provides the dynamics.
- **Breakable:** threshold force/torque on drives or constraints → break event → swap to destruction asset or free the mechanism (`ue-chaos-destruction-engineering`).
- **Animated hybrid:** Kinematic platforms/handles for set mechanisms (elevators, doors) — animate, don't solve; reserve solvers for player-interactable physics.

## Physics Control vs raw constraints

| | Raw constraints (ConstraintComponent) | Physics Control |
| --- | --- | --- |
| Authoring | C++/Blueprint per constraint | Operator graph asset, art-directable |
| Animation integration | Manual | `AnimNode_RigidBodyWithControl` |
| Best for | One-off joints, ragdolls, breakable welds | Graphs of bodies: ropes, trailers, swinging, secondary motion |
| Replication | Per-actor properties | Asset + animated parameters |

Prefer Physics Control for multi-body mechanisms and anything artists need to tune; raw constraints for simple/one-off joints and ragdoll.

## Stability checking workflow (shared kernel)

`physics_stability_check` accepts spring/rope/joint/contact constraints:

- stiffness (N/m or equivalent), damping, masses, rest length, XPBD compliance, max mass ratio.
- Outputs: per-constraint natural frequency, stability margin (dt·ω), damping ratio, mass-ratio warnings, recommended substeps.
- Run before authoring (design-time) and after any stiffness/mass change (tuning-time).

## Breaking and damage integration

- Break thresholds from the material damage model (`ue-material-physics-engineering`): joint strength ≈ material-specific (welded steel > bolted > mortared stone).
- Break events route to gameplay (audio, debris spawn, state change) and to persistence (broken joints saved — `ue-world-simulation-state`).
- Test break cascades: one broken joint should not instant-collapse a well-designed mechanism (redundancy — see `ue-structural-failure-engineering`).