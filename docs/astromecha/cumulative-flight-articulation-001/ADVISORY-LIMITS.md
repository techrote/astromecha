# Cumulative evaluator: braking advisory limit

This note applies to application `66d846aaf5e0f1c6cfada8bd97b9a7744b452ad1`, tree `70ee3df14a852c760a7836a8d82d4140be400ff3`.

The HUD's **IDEAL BURN** distance is approximate. Its current calculation uses the spacecraft hull's mass. The ordinary industrial assembly has a 12,800 kg hull and 1,200 kg of physical arm links, for 14,000 kg total. Consequently the displayed ideal distance is **8.57% shorter** than the corresponding ideal whole-assembly calculation at the same speed, throttle and available main thrust. Multiply that displayed component by **1.09375** to obtain the whole-assembly ideal value. Turn distance and spool allowance are separate estimates; none of these values guarantees a stopping point.

Plan braking early and monitor actual speed and target-relative motion. Actual main-engine forces, rigid-body masses, articulated reactions and inertia are unaffected by this display limitation. The retrograde low-speed cutoff separately uses the hull mass to estimate a conservative remaining spool impulse; that calculation has not been changed.

## Evidence and disposition

`presentation/astromecha/player_rig.gd::get_propulsion_observation()` computes main deceleration as available main force divided by `ship.mass`, then derives ideal distance as speed squared divided by twice that deceleration. `gameplay/astromecha/flight/mecha_body.gd::configure()` reserves the physical links' mass from the nominal assembly mass. `presentation/astromecha/flight_hud.gd` labels the result IDEAL BURN and shows turn/spool advisory wording.

This bounded display mismatch was found during source review after the exact-source native campaign passed. It is retained explicitly for this experimental candidate. If another evidenced failure requires a successor application, use the nominal whole-assembly mass for this advisory and add a scoped arithmetic check. Do not change the conservative spool cutoff or physical forces merely to correct the display.

## Successor correction

The subsequent recorded weak-throttle approach failure required another corrective candidate. That successor now uses `max(ship.mass, ship.assembly_nominal_mass_kg)` for the ideal burn-distance component and exposes `braking_reference_mass_kg` in the observation. The shared real-travel native probe verifies 14,000 kg, the actual 12,800 kg hull, and the resulting distance arithmetic. Source and extracted-release gates require all 35 cumulative checks. The conservative spool cutoff and actual physical forces are unchanged. Qualification results belong to the successor's exact application identity in the current continuation manifest; this note preserves the original `66d846a` limitation.
