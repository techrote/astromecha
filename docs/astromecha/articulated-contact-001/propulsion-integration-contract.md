# Propulsion programme handoff

The initial remote inventory did not contain the concurrent propulsion branch.
At 03:09 UTC on 13 December 2026 it existed as PR #10, head
`36c45cf8c5096419a847e8ad2a7cd6909b676226`. Its application candidate was
`21ea4d710a0fcd01052eeef345c4610a5e51094d`, with successful native Linux/Windows
qualification but incomplete final browser and publication admission. Tooling
successor `5301fcd6856866bf6803ff8c7e3e237ef520de6c` was rerunning the browser
campaign. It was therefore an active donor, not an admitted dependency.

This arm product retains the qualified integrated application's flight preset.
It does not modify the propulsion branch. Its approach demonstrations use that
reference's physical W main burn, B reverse RCS and Z manoeuvring authority;
they do not claim to qualify the ESDF turn-and-main-engine retrograde procedure.

## Independent mechanical interface

The arm and grip modules receive the authoritative hull RigidBody3D, identity
world root and 60 Hz physics cadence. They apply finite equal/opposite internal
wrenches and do not alter the propulsion command packet, allocator, throttle,
flight mode, aiming ray or camera transforms. Hull forces from main engines and
RCS therefore combine naturally with actual link, grip and contact reactions.

The industrial assembly remains 14,000 kg. One-arm allocation is 12,800 kg hull
plus 650/450/100 kg upper/fore/pad bodies. Mechanical mass reservation occurs in
`MechaBody.configure(profile, assembly)` before shape/inertia construction.
The original nozzle force capacities remain unchanged. Any future integration
must retain this reservation and measure assembly COM/inertia; using residual
hull mass as total craft mass would overestimate acceleration or assistance.

## Controls and merge surfaces

The provisional U/I/O/bracket/N/Backslash arm inputs have no overlap with the
documented ESDF preset. They do not consume ESDF, the reserved number row, LMB
weapon operation or RMB camera orbit. The arm HUD remains separate from the
flight HUD. Course entry is an explicit reset signal; pause/focus loss clears
extension intent without applying hidden braking or releasing a valid grip.

Future integration should preserve both signal paths in `player_rig.gd` and
`flight_hud.gd`, both observer dictionaries, the arm mass options in
`mecha_body.gd`, and the source-gated qualification suites. Browser pilots must
explicitly select the intended flight preset. The current arm pilot must not
interpret W/B/Z as ESDF actions after a default-preset change.

The required combined replay is an ESDF main burn, finite retrograde attitude
turn and deliberate main burn, residual approach, physical contact, grip with
engine disengaged, pull, push and inertial release. The presence of separate
green propulsion and arm tests does not substitute for that combined replay.
