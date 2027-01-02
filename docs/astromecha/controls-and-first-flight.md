# ASTROMECHA — controls and first flight

Start with **Heavy industrial / Assisted manoeuvring / Standard field**. This is a
14 tonne machine with approximately 4.0 m/s² main-engine acceleration and only
0.4 m/s² lateral adjustment. Flight assistance does not clamp ordinary travel speed. The thrusters and the
camera respond differently: your command is admitted on the next physics step,
while the actual engines have finite force and spool.

## Keyboard and mouse

| Input | Function |
|---|---|
| Hold **W / Shift** | Main engines; release both to stop requesting thrust |
| **Mouse wheel** | Camera zoom by default; optional retained throttle in the console |
| **X** | Cut main throttle; release W/Shift or the controller trigger before reapplying |
| **Z / S** | Fine forward/reverse manoeuvring thrust |
| **A / D** | Lateral translation |
| **Space / Ctrl** | Vertical translation |
| **Mouse** | Independent, immediate screen-space aim in every flight mode |
| **C** | Centre the aim cursor without rotating the hull or camera |
| **Arrow keys** | Direct hull pitch/yaw commands |
| Hold **F** | Explicit finite hull alignment toward the aimed point; release to cancel |
| **Q / E** | Roll the hull; while RMB is held, roll only the camera |
| Hold **B** | Cut latched main throttle and request strong finite braking/recovery; deliberate rotation remains available |
| **Tab** | Cycle manual, assisted and precision modes |
| **1 / 2 / 3** | Select manual, assisted or precision directly |
| Hold **right mouse** | Independent camera orbit; release to keep the new view |
| **R** | Toggle full hull attitude lock with smooth acquisition; unlock retains the view |
| **+ / −** | Move the chase camera closer/farther |
| **Left mouse** | Fire the mounted tool at its actual cadence |
| **G** | Switch impact driver / excavation pulse |
| **T** | Select the object under the tool ray, or the nearest suitable forward landmark |
| **Y** | Toggle target-relative translational damping against the selected body |
| **F4 / F5** | Toggle translation / rotation damping independently |
| **F1** | Show the controls reference |
| **F3** | Show engineering diagnostics |
| **F9** | Start/stop sustained performance capture |
| **Esc** | Pause and open the complete flight console |

Mouse movement controls only the free aiming cursor, regardless of flight mode.
It never requests hull rotation or camera motion. The default view follows craft
translation but not hull pitch, yaw, roll or recoil. Hold RMB to orbit the camera,
then release to retain the view. R smoothly acquires full hull attitude lock, including roll; pressing R again retains the current independent view.
Arrow keys and Q/E control the physical attitude; holding F deliberately aligns
the craft toward the current aimed point using finite actuators. Release F to
cancel held alignment. The console also offers F toggle operation. Manual attitude input or independent orbit cancels alignment; press F again to resume. Alignment activation is cleared on focus loss, pause, recovery and control reset, and never restored from saved preferences.
Camera-relative trim is the default; main thrust is always hull-forward.
The moving starfield remains off by default.

When the application loses focus, it cuts latched main thrust and opens the paused
console. Held flight controls must be released before input rearms. Releasing a
menu button therefore does not accidentally fire the tool or resume a held burn.

## Controller

| Standard mapped controller input | Function |
|---|---|
| Left stick | Lateral and fine forward/reverse translation |
| Right stick | Pitch/yaw |
| Right trigger | Analogue main propulsion |
| Left trigger | Finite braking/recovery |
| Right / left bumper | Up / down translation |
| D-pad left / right | Roll |
| A | Fire |
| B | Switch tool |
| X | Select target |
| Y | Cycle flight mode |
| Start | Flight console |

Controller deadzone, response curve and pitch inversion are available in the console. The current
mapping uses Godot's standard joypad layout; physical device ergonomics and unusual
controller mappings still require owner testing. The keyboard/mouse event path is
covered by executable input tests.

## Reading the machine

The circular reticle is the requested aim (cyan when ready, amber outside the arc). The small diamond shows the
actual mounted tool direction within its widened 35-degree cone. **OUT OF ARC**
means the shot is inhibited; hold F or turn the hull with the arrows. The aim
cursor is independent from the hull and the physical tool ray. The cyan **TRAVEL** marker shows velocity,
which can differ substantially from where the craft points. If it is outside
the view, an edge indicator shows the direction.

The main-throttle number is your request, while its bar and the visible exhaust
follow actual delivered output. Exhaust and procedural machinery audio come from
individual actuator output rather than movement keys. The braking-distance
estimate uses the current attitude and available authority; spool and changing
orientation can increase the actual distance.

The selected-target range is explicitly labelled **AIMED SURFACE** when the tool
ray hits that target, otherwise **OBJECT CENTRE**. Surface closing speed includes
the target's rotational point velocity. It is not a guarantee of nearest-obstacle
clearance. Y matches translational velocity with the selected body's motion
through finite thrusters; it does not lock position or orientation to the asteroid.

In **manual**, releasing a centred control preserves physical momentum. In
**assisted**, untouched axes are damped through available thrusters. **Precision**
reduces ordinary manoeuvring authority and rotational rate requests for close
work. B remains a stronger, finite recovery request in every mode. The independent
damping switches apply to assisted and precision operation.

## A first working pass

The initial work asteroid is **The Anvil** ahead of the craft. Begin with a short
main burn and watch both speed and the travel marker. A three-second burn already
creates a meaningful approach; hold B well before the surface rather than waiting
until the rock fills the screen. Z/S and lateral/vertical jets are for final
adjustments. Reorienting the craft takes time, especially in the industrial loadout.

Select the asteroid with T, optionally enable target-relative damping with Y, and
try precision mode for the final approach. Use C to centre the cursor when
you want rotational damping to settle the machine. Put the small tool diamond on
the surface. The impact driver supplies a discrete 4 MJ pulse and a physical
1,200 N s reaction at the arm-mounted muzzle. The excavation pulse supplies
0.4 MJ and 200 N s at a faster cadence. The world accounts separately for tool
impulse and the bounded fracture-energy release.

The tool resolves its impact using a ray from the real muzzle, limited to 600 m
for the primary and 360 m for the excavation pulse. A travelling projectile body
is not simulated. A missed shot still produces recoil, with the emitted momentum
leaving the modelled interaction; a hit supplies the paired impulse to the target.

For repeated firing, hold B to brace with the stronger finite counter-thrust,
while using small deliberate steering inputs to keep the tool aligned. The craft
still moves and turns under recoil. Detached material remains physical: move
around it or continue working it rather than expecting it to disappear. Compare
striking one region repeatedly with working different areas of the surface.

After working the Anvil, use the **Needle Gate** to the right for a gap traversal,
the **Underway** shelf below-left for vertical manoeuvring, and the **Cathedral**
or **Iron Crown** for a longer committed burn. A bad collision can tumble the
craft. The default camera remains independent even at low angular speeds, so
recoil and tumbles do not drag the view. B recovers the physical machine through
real thrusters. R toggles explicit hull attitude lock; unlock returns to independent view without a rotation snap.

## Tuning, reset and evidence

Esc exposes mouse sensitivity, controller deadzone/curve, assistance strength,
precision authority, camera distance/orbit sensitivity, audio level, independent
damping, translation frame, handling profiles and environment density. Numeric
slider values are visible. **Open captures folder** opens the saved performance
evidence, and **Quit to desktop** finishes any active capture. Changing a physical handling profile explicitly
respawns the craft at the start while retaining excavation. Selecting a field
density restarts the seeded field and clears its excavation/debris, as labelled.
**Return craft to start** performs the same explicit respawn with the current
configuration if a collision or long drift has left you away from the working area.

The selected 1,200 N s primary was chosen after a Rapier comparison of eight shots
at 1.35-second cadence. The earlier 4,000 N s trial reached 1.067 rad/s peak angular
speed and was still spinning at 0.681 rad/s after the recovery period. The selected
primary reached 0.119 rad/s with ordinary assistance and 0.066 rad/s while B-braced.
Bracing reduced accumulated orientation change from approximately 51.6° to 12.8°;
it did not erase the recoil or lock attitude. See the executable
`tests/astromecha/presentation_recoil_comparison.gd` and its source-matched report.

`tests/astromecha/presentation_test.gd` covers actual synthetic key events, main
request/release, mode selection, mounted-ray firing, recoil, pause/resume, focus
loss, control rearming and camera recovery from a real angular impulse. These are
scripted functional results. Human enjoyment, physical-controller feel and the
owner's Windows hardware performance remain owner evaluations.

The numerical operating envelope remains explicit: the native backend retains
a 10,000 m/s safety ceiling, while 600 m/s has been exercised only in empty-space
flight qualification. Representative collision testing covers speeds up to
40 m/s. That empty-space result is not a claim that high-speed asteroid impacts
are qualified or safely navigable.

## Camera experiment 002

In the flight console (**M** in Web, **Esc** natively), choose **Rigid reference**,
**Radial elastic tether**, or **Three-dimensional elastic centre**. Wheel zoom
sets the rest distance. Spring response, damping ratio and maximum displacement
are available alongside the ordinary control and environment settings. Rigid is
the conservative startup default. For a noticeable initial elastic comparison,
try radial following, 2 rad/s response, damping ratio 1.0, maximum displacement
3 m and rest distance 24 m; this is an experimental suggestion, not owner acceptance.

The view has no pole or horizon limits. Hold RMB and sweep repeatedly upward
or downward for a complete orbit. RMB+Q/E rolls the view without rolling the
hull. Starting an independent orbit explicitly disengages R lock. The HUD shows
FREE VIEW, ACQUIRING LOCK, HULL LOCKED, or a reported obstruction. Exact lock
means the full camera quaternion matches the rendered hull and its position is
straight astern. Elastic modes become axial while locked.

With F and R together, the requested aim point is retained in world space and
its marker is reprojected as the hull turns. Deliberate mouse movement retargets it.
The physical muzzle aims toward that same point and still hits the first real
obstruction. The diamond remains the predicted physical impact, not a promise
of a completed hit. An off-screen retained target inhibits firing and displays
a notice. No camera movement writes a spacecraft force, pose or velocity.

Use the unchanged [public reference](https://techrote.github.io/astromecha/evaluation/)
for the original G-held alignment and former orbit behaviour. Experiment002
saves its preferences separately. Historical reports retain their original
bindings; current instructions on this branch describe F alignment / G tool.
