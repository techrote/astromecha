# Articulated contact 001 — player and laboratory interface

Status: experimental / Draft / HOLD. These are intent and presentation interfaces;
only qualified physical runtime results can establish contact or momentum behaviour.

## Controller integration

Create `presentation/astromecha/arms/arm_controls.gd` once for each player generation,
add it to the application, then call `setup(app, arms, grips)`. The two arrays have
matching selected-arm indices. Empty arrays are valid: the ordinary flight scene
continues to expose a discoverable laboratory entry without adding physical mass.
Connect `laboratory_reset_requested(scenario)` to the application's explicit course
reset. Connect `rig.arm_laboratory_requested(scenario)` to that same reset handler.
Set `controller.selected_course` after course construction so Backslash repeats the
actual selected course. Retire the controller before retiring physical arm bodies.

The controller queues key requests to physics ticks. It sends target references,
extension intent and grip/release requests. It never writes a body's transform,
mass or velocity and never submits flight controls. Menu and focus interruption
zero extension intent; the operator must release arm keys before resuming actuation.
A held physical grip remains a physical grip while the operation mode is idle.

I captures the actual ray-hit body and material-local surface point. While arm
operation remains enabled, assisted reach follows that same point through the
body's current material frame, including translation, rotation and principal-frame
changes. It submits only `set_target_world` references to the finite arm actuator;
the cursor remains independent and the hull receives no position or velocity
correction. This corrected a recorded long-approach failure in which a hull-local
reference drifted away from the asteroid as the assembly changed attitude.

The reference holds a weak body reference and retires on body removal, retirement,
support removal or any material-generation change. Generation change conservatively
cancels reach; the separate grip subsystem can preserve a proven attachment across
unrelated excavation. Acquiring/releasing a grip, stowing, or issuing explicit free
extension ends tracking so pull/push owns its own finite reference. `reach_reference`
observations expose the body, material point and generation without serializing a
live object reference. No ray from the camera can grant a grip by itself.

## Temporary controls

| Input | Action |
|---|---|
| Backslash | Explicitly reset the selected arm contact course |
| U | Enable or leave arm operation mode |
| I | Reach the aimed surface; press again to stow, when ungripped |
| O | Acquire a valid nearby pad grip, or release the held grip |
| Hold [ | Retract / pull using the arm's finite physical actuator |
| Hold ] | Extend / push using the arm's finite physical actuator |
| N | Select the next installed arm, if present |

O release remains available outside arm operation mode. LMB still fires the ordinary
tool, RMB still orbits the camera, and all flight/attitude/main-engine controls retain
their existing meaning. The number row is unchanged. K/L retain their existing
render-profile and render-scale controls. These temporary arm bindings are deliberately
separate from the concurrent ESDF propulsion-management preset.

The flight console exposes explicit course buttons for compliant contact, powered
approach, dynamic anchor, and fragment handling. These create new initial conditions; they
must not be represented as in-flight physical manoeuvres or hidden assistance.

## Observation

`snapshot()` supplies one bounded selected-arm observation with arm and grip
snapshots, latest input/event sequence, operation mode, selected course and failure
reason. Root Web observation should publish this as `astromechaState.arms` using the
existing vector serializer. High-rate laboratory rows should include the same physical
arm/grip information where required for force and momentum analysis. `get_events()`
provides the bounded last 256 controller events; older discarded events are counted.

The HUD projects actual physical pad and anchor positions. It distinguishes reach,
valid contact envelope, engaged grip, failed acquisition and high load. Diagnostic
render profiles that hide the normal HUD also hide arm instruments. World markers
are visual observations and never collision or acquisition authority.

Start contact approaches at approximately **0.2 m/s relative speed** after deliberate
braking. Native exploration retained unsafe subsequent hull impacts at 0.5–2 m/s;
0.25 m/s was the useful tested low-speed case, not a universal guarantee. The HUD
shows a brake warning when a nearby pad candidate exceeds 0.25 m/s. A grip acquisition
envelope is distinct from a qualified arm-only stopping envelope.

## Ordinary-input browser laboratory

The existing `tools/astromecha/gameplay_lab/pilot.py` remains the execution path.
Its console observer now recognises visible `action` buttons in addition to options,
sliders and toggles. Clicking an arm course button waits for the observed new player
generation and selected course; it does not call a game setter. Its recording is
continuous from context creation through scenario cleanup. Retain failed recordings
and replay after an evidence-driven correction; a completed input script alone is
not a physical or subjective gameplay acceptance.
