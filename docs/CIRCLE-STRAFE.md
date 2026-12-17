# Reusable Astromecha circle-strafe

This is one bounded manoeuvre, not an autopilot suite. The same script can strafe around a moving target or a fixed point. A plane normal gives horizontal, vertical or tilted circles on a sphere around the point. The target never needs to be an asteroid.

## Run it

Use the Godot 4.7.2 / Rapier3D 0.36.1 build from the repository root. Run a separate session, not inside an ongoing playtest. Removing `--headless` opens the scripted session onscreen; this is not a button in the live mouse panel.

```sh
# Fixed point in empty space, quarter-circle, no tool activity
godot --headless --path . --fixed-fps 60 --script res://tests/astromecha/circle_strafe_run.gd -- --point=0,0,180 --radius=85 --speed=4 --arc=90

# Reverse tilted arc around The Anvil, no tool activity
godot --headless --path . --fixed-fps 60 --script res://tests/astromecha/circle_strafe_run.gd -- --normal=0.28,1,0 --direction=-1 --radius=105 --speed=5 --arc=120

# Optional separate mining test on The Anvil
godot --headless --path . --fixed-fps 60 --script res://tests/astromecha/circle_strafe_run.gd -- --mine
```

Radius and corridor are metres; speed is metres per second; arc is degrees; normal and point are world-space triples. Defaults: radius 91, speed 6, arc 360°, normal +Y, direction +1, corridor ±9 m, maximum forward throttle 26%, timeout 180 simulation seconds. Adjust with `--radius`, `--speed`, `--arc`, `--normal`, `--direction`, `--corridor`, `--max-throttle` and `--timeout`, using `--name=value`. A point override and `--mine` cannot be combined. No firing by default. The runner uses the project's fixed 60 Hz physics rate.

## Reuse it

[Controller](../gameplay/astromecha/flight/circle_strafe.gd): call `start(config, propulsion.profile)`, then `step(dt, ship_position - centre, ship_velocity - centre_velocity, orthonormal_hull_basis)` each physics tick. Submit the returned dictionary through normal propulsion admission with current generation and monotonic sequence. A zero command ends actuation, not momentum. Caller owns arming, stop/manual takeover, target lifetime, collision clearance and firing. Call `stop()` on takeover and submit `neutral()` immediately; don't hold the last command. There is no route planning, obstacle avoidance, teleportation, reverse thrust or axial trim. A corridor is a refusal limit, not a promised path or clearance envelope. The controller refuses degenerate geometry, non-finite input, infeasible speed/turn combinations and timeout. This first pass has no persistent settings or live UI binding.

The earlier [direct playtest and original mining script](MOUSE-FLIGHT-PANEL.md) remain unchanged. The reusable controller and the standalone runner are separate so a camera/checkpoint/mining tool can reuse the same move without inheriting any firing behavior.

## Windows DevRig evidence

- `--self-test`: 17/17, including cancel-to-neutral, bad config, singular geometry, corridor exit, reverse arc and timeout.
- Empty point: 90.01°, 85.16–90.99 m, 33.82 s tracking and zero chunks.
- Tilted reverse Anvil pass: 120.03°, 98.73–104.82 m, 43.02 s tracking and zero chunks.
- Anvil mining lap: 360.06°, 91.26–96.16 m, 95.78 s tracking, 14 chunks and 6,750,931.56 kg detached.
- Explicit one-second timeout stopped before tracking, with zero chunks. Normal propulsion rejected no commands across the four runs.

All application receipts use the actual native Rapier3D scene. These are headless runs; the windowed replay has not been visually verified.
