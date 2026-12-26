# Vehicle Dynamics Principles (gameplay-tuning level)

## The four-contact-patch model

A wheeled vehicle's entire behaviour reduces to four contact patches: each patch transmits longitudinal force (drive/brake), lateral force (cornering), and normal load (suspension). Tune in this order:

1. **Normal load distribution** (static + load transfer): sets how much grip each wheel has at any instant.
2. **Tire friction curves** (slip → force): sets peak grip and how it falls off past peak (the drift/stability boundary).
3. **Suspension** (spring/damper/travel + anti-roll): sets load transfer rate, ride comfort, wheel hop.
4. **Steering/drivetrain** (steering angle vs speed, gear ratios, torque curve, brake balance): sets the driver's control authority.

## Load transfer

Longitudinal: `ΔF = m·a·h / L` (acceleration × CG height / wheelbase) shifts load front/rear. Lateral: same with cornering acceleration and track width. Consequences:

- Braking hard shifts load forward → front grip up, rear grip down → rear lock tendency (tune brake balance).
- Cornering shifts load outward → inside wheel lightens → inside-wheel lift-over if CG high/track narrow (rollover criterion ~ T/2h vs lateral g).
- Suspension stiffens transfer *rate* (how fast load moves), not the total — soft suspension delays transfer (body roll), stiff transfers instantly (flat but jittery on rough ground).

## Tire slip behaviour

Friction vs slip ratio (longitudinal) and slip angle (lateral) rises to a peak then falls:

- Peak before falloff = predictable grip; abrupt falloff = snap oversteer.
- Surface changes scale the whole curve (wet ×0.6, ice ×0.1) and can flatten the peak (lower μ, earlier saturation).
- Load sensitivity: μ decreases slightly with normal load — heavy loads grip proportionally less (why trucks outbrake poorly).
- Combined slip: longitudinal + lateral share one friction circle — braking while cornering steals cornering grip (the core of trail-braking feel).

## Suspension tuning recipe

1. Set ride height + static spring rates for target ride frequency (~1–1.5 Hz street, 2–3 Hz off-road).
2. Damping: compression ~0.3× rebound ratio for street; more rebound control for off-road (avoid floating over bumps).
3. Travel: enough that bumps don't bottom out at design speed (check depenetration impulses on rough terrain).
4. Anti-roll bars: tune roll stiffness distribution (front bar → understeer bias).
5. Stability check: wheel-hop `ω = sqrt(k/m_corner)`; `dt·ω < 2` at 60 Hz caps k for light corners (kernel check).

## Surface interaction loop (with granular deformation)

1. Wheel contact samples surface class + state (moisture, compaction, rut depth).
2. Friction multiplier + rolling resistance applied to tire curves.
3. Wheel slip × load writes deformation stamps (rut depth ∝ slip × load / surface resistance).
4. Compaction accumulates with traffic → grip rises, rut resistance falls.
5. Visuals (ruts, dust/snow spray) + audio follow the same state.

This loop is why "the car feels heavy in mud": high rolling resistance + low grip + visible ruts + spray, all from one state channel.

## Damage model (arcade-to-mid spectrum)

- Impulse-magnitude thresholds per panel/system (solver impulses are free from the physics scene).
- Deformation: morph/dent blends at hit locations (cheap, repeatable); Physics Control for dangling/broken parts.
- Performance curves: engine power, max steering angle, brake force degrade with damage; catastrophic threshold → wreck state (swap to destruction asset).
- Keep damage state replicated lightly (enum + a few floats), not per-vertex.

## Air and water (arcade level)

- Drag: `F = ½ρv²C_dA` opposite velocity; lift similar with C_l. Quadratic terms dominate at speed; linear terms for damping feel.
- Angular stability: pitch/yaw damping proportional to angular velocity; control surfaces add torque ∝ v² (effective at speed, useless at hover — realistic enough).
- Water: buoyancy per hull volume (see fluid skill), propulsive thrust along hull axis, rudder torque ∝ v², drag quadratic — boats feel "heavy" because drag scales fast and buoyancy is soft.

## Budget rules

- Per wheeled vehicle: chassis + 4 wheels + ~4–8 constraints ≈ 8–12 solver bodies. Size scenes with `physics_budget_estimate`.
- LOD vehicles: far vehicles → no solver (simple movement + animation); mid → solver at reduced rate; near → full.
- Replication: quantize position/rotation/velocity; event-based damage; never replicate deformation meshes per-frame.