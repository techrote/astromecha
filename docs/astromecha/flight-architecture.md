# ASTROMECHA native flight architecture

Disposition: **Draft / HOLD**. Human handling acceptance belongs to the owner.
The new game uses `gameplay/astromecha/flight/`; the recovered Entropy Station
spacecraft model, its 2D adapters and all historical adverse tests remain intact.

## The machine

The default is a 14,000 kg industrial mecha. Its two main engines can supply
56,000 N. Routine lateral jets can supply 5,600 N, vertical jets 4,200 N, forward
trim 4,200 N and reverse braking jets 14,000 N. Main thrust therefore provides ten
times the lateral acceleration. A full main burn reaches roughly 10.3 m/s in
three seconds after accounting for spool. At 12 m/s, a forward-facing stop needs
about 73.5 m in the measured finite-braking test. Turning the main engines around
can provide stronger braking, but reorienting the machine takes time.

| Authored loadout | Mass | Main acceleration | Lateral / vertical acceleration | Reverse braking | Assisted yaw rate |
|---|---:|---:|---:|---:|---:|
| Heavy industrial | 14 t | 4.0 m/s² | 0.40 / 0.30 m/s² | 1.0 m/s² | 10.3°/s |
| Orbital general purpose | 10 t | 6.5 m/s² | 0.80 / 0.65 m/s² | 1.5 m/s² | 16.6°/s |
| Survey / interception | 6.5 t | 8.0 m/s² | 1.50 / 1.30 m/s² | 2.0 m/s² | 24.6°/s |

These are authored maximum command authorities with intact actuators. Concurrent
translation and rotation must share the same nozzles; actual delivered wrench can
be lower. Manual angular rate has no gameplay clamp. Assisted rates are desired
rates pursued through finite forces, not assigned angular velocities.

Mass and the principal inertia tensor are explicit engineering placeholder
properties. They are independent of render meshes and of the nine-shape convex
collision approximation. Industrial principal moments are `(58000, 65000, 72000)`
kg·m², with COM at the authored hull origin. Replacing the artwork must not silently
change these properties. A future physical component transaction must explicitly
supply its mass/COM/inertia and preserve momentum.

## One physical authority

`mecha_body.gd` is the sole spacecraft movement authority. It extends
`RigidBody3D`, requires actual `RapierPhysicsServer3D`, and applies positioned
forces on physics ticks. Its authored axes are +X starboard, +Y dorsal and -Z
forward; mass properties and nozzle positions use metres. The body's world basis
rotates local forces into world space. Linear and angular damping are explicitly
REPLACE/zero and gravity is zero.

`submit_command()` validates finite vectors, booleans, throttle and optional
integer generation/sequence fences. An accepted command enters a pending queue;
the latest valid command is admitted at the next physics tick. Presentation runs
before the body (`process_physics_priority = 10`) so intent can be admitted on the
same fixed tick. Invalid commands do not change command state or advance the
sequence cursor. Normal input, assistance and braking never overwrite body
position, orientation or velocity.

`configure()` is a pre-tree operation. Switching loadouts requests an explicit
respawn through the parent scene; it does not change a flying body's mass while
leaving its momentum unexplained. The field can remain intact across that respawn.

The inherited stock Rapier custom-mass publication issue is handled with the
bounded, previously documented transaction: flush queued transform notification,
reset native mass properties, restore the explicit mass/COM/inertia and apply a
zero impulse to force the pending recomputation. It supplies no momentum. Real
force/impulse response is the verification oracle; the stock wrapper's direct
inverse-inertia-tensor getter is not a reliable general oracle for custom tensors.

## Finite actuators

`thruster_system.gd` contains a compact, three-dimensional actuator model. There
are two main engines and 24 RCS nozzles, four for each signed axis. RCS allocation
solves a bounded nonnegative force/torque request; each actual nozzle is between
zero and its available maximum. Main engines are commanded independently and
never silently used by an autopilot. Loss of an engine can therefore leave torque
that the remaining RCS cannot fully counter.

Main engines have a 0.42 s rise and 0.18 s fall time constant on the industrial
loadout. Industrial RCS rises in 0.065 s and falls in 0.045 s. Commands register
immediately. The slow machine response comes from force, inertia and actual
actuator spool rather than an input delay. Each fixed step applies the analytic
interval mean of the exponential spool; a three-second burn at 30, 60, 120 and
240 Hz yields the same impulse to the reported float precision.

The two main nozzles are at `(±1.36, 0, 4.0)` m. Their force points forward, so
moving the exit plane aft does not manufacture pitch/yaw torque. RCS positions
are symmetric about the COM at the current placeholder attachment extents. The
visual rig consumes each nozzle's actual interval output, demand and health.
There is no generic animation triggered merely by a movement key.

## Handling modes

**Manual** interprets translation and rotation as direct bounded physical force
and torque requests. Releasing the controls lets nozzle spool decay and then
preserves drift and spin within the native solver's measured numerical envelope.

**Assisted** keeps translation inputs as thrust requests. When a local axis has no
pilot demand, it damps unwanted velocity along that axis through available RCS.
Forward damping is suspended while main engines are commanded or their physical
spool tail is still significant. This prevents assistance fighting the pilot's
main burn. Rotation inputs request deliberate angular rates; finite RCS pursues
them and damps released rotation. Translation and rotation assistance can be
disabled independently. Selecting a reference body changes the velocity reference
to that body's COM velocity. This is relative drift damping, not an orbital or
surface-following autopilot.

**Precision** reduces ordinary RCS force and torque authority to 24% on the heavy
machine and reduces requested angular rates. It provides fine positioning without
an artificial speed clamp. The main engines remain powerful in precision mode;
the pilot's main-thrust command still has its normal significance.

**Held brake / recovery** cuts main demand, requests finite counter-thrust and
allows deliberate rotation while using more of the same RCS array to recover
untouched rotational axes. Commanded axes retain ordinary turning limits;
precision steering stays fine while braking translation. Industrial requested angular
recovery acceleration is bounded at `(0.40, 0.50, 0.40)` rad/s² before allocation.
It adds no actuator or invisible torque. Held recovery uses its own feedback
gain even when the ordinary assistance-strength slider is at minimum or both
assistance toggles are off. The industrial brake rotation gain is 2.4 s⁻¹; the
ordinary rotation gain remains 0.58 s⁻¹. This distinction is important after a
poor collision: a protruding tool can convert impact momentum into substantial
spin, while routine turning authority is intentionally slow. A free-body 3 rad/s
spin falls to below 0.000002 rad/s after 12 seconds of recovery in the qualification
fixture. Concurrent translation consumes RCS authority and can make recovery take
longer. Camera tumble recovery is presentation state only.

A measured eight-shot comparison also informed bracing: the original 4,000 N·s
primary impulse overwhelmed normal attitude authority. The selected 1,200 N·s
primary keeps ordinary reaction manageable; held B reduces eight-shot attitude
drift from about 51.6° to 12.8° while permitting deliberate steering. Its faster
recovery is still produced by the same finite physical jets. Tool fracture energy
and target impulse are separate quantities, recorded by the destruction system.

The brake feedback gain was increased near zero speed after the first measured
12 m/s stop still retained 0.249 m/s at 15 seconds. The corrected gain reaches
about 0.021 m/s at that time with the same one-metre-per-second-squared maximum
reverse authority. The initial failure remains in the evidence file.

## Interfaces for later work

- `set_tuning({assist_strength, precision_scale})` changes bounded control gains
  and requested precision authority through the ordinary in-game interface.
- `set_thruster_health(id, fraction)` degrades a real actuator; the allocator and
  stopping estimate see its reduced capacity. Unavailable force remains a visible
  residual instead of being synthesized.
- `set_reference_body()` / `clear_reference_body()` provide a moving velocity
  reference without an additional movement authority.
- `velocity_at_local_point()` supports physical attachment points and contacts.
- `get_telemetry()` reports actual and requested local wrench, every actuator,
  mode, profile, world/local velocity, angular velocity, source sequence and cost.
- Ordinary tools use `RigidBody3D.apply_impulse()` at their physical mount. The
  asteroid system owns the target impulse; the tool owns shooter reaction once.

The stopping-distance display is explicitly an **optimistic bound at the current
orientation**. It projects the available symmetric braking envelope along current
relative velocity. Spool, simultaneous angular corrections, changing orientation,
obstacles and actuator damage can increase actual distance. It is not a guarantee
that a collision will be avoided.

## Qualified envelope and retained limits

The new numerical flight suite passes 170 checks and exercises analytic spool impulse, all three
principal torque axes, inertial release, finite assistance and recovery, simultaneous
turning/braking, target-relative precision operation, reference deletion, command
fences, independent assistance, damage and loadout distinctions. It verifies the
actual native backend rather than only the selected project setting.

The first strict principal-axis coast predicate (`relative drift < 1e-5`) failed:
measured drift was 0.015% over six seconds. A bare, uncommanded stock Rapier body
reproduced drift of about 0.036% over ten seconds. Those observations are preserved
in `flight-initial-adverse-evidence.json` and
`flight-angular-control-observation.json`. The ASTROMECHA operational coast
contract is explicitly **at most 0.1% world-angular-momentum drift over ten
seconds at the tested spins up to about 0.3 rad/s**, rather than a claim of exact
angular conservation. Coupled-spin drift measured approximately 0.0245% over ten
seconds. No historical donor predicate is changed and general angular contact
conservation remains unqualified.

The separate 31-check collision suite checks the complete nine-shape industrial craft
against a 5 m radius, 400 t convex body moving at 0.18 m/s. Head-on speeds of 5,
20 and 40 m/s produce actual contacts without crossing; near misses and disabled
collision masks preserve free motion. These are bounded ordinary-gameplay tests.
The donor's small opposing-body CCD failures and angular-contact evidence remain
adverse. Tiny, fast opposing fragments, arbitrary grazing contacts and 600 m/s
collisions are not admitted by this suite.

Stock Rapier registers `physics/rapier/solver/normalized_max_linear_velocity` with
a default of 400 m/s. ASTROMECHA sets the remote numerical envelope to 10,000 m/s
so normal physical main thrust is not silently limited at 400. A real 600 m/s
empty-space initial condition remains at that speed, and a three-second main burn
reaches about 610.26 m/s. This is a flight/setting test, **not high-speed collision
qualification**. No owner control-feel or TITAN RTX frame-pacing acceptance is
claimed from hosted execution.

## Reproduce

With the authenticated native dependency stage prepared:

```sh
godot --headless --path . --fixed-fps 60 --script res://tests/astromecha/flight_test.gd -- --report=/tmp/flight.json
godot --headless --path . --fixed-fps 60 --script res://tests/astromecha/flight_collision_test.gd -- --report=/tmp/flight-collision.json
godot --headless --path . --fixed-fps 60 --script res://tests/astromecha/flight_angular_probe.gd -- --report=/tmp/flight-angular-probe.json
```

The third command is an independent backend diagnostic, not a substitute for the
full inherited adverse collision campaign. Final product qualification must be
associated with the parent's exact selected commit/tree and extracted package.
