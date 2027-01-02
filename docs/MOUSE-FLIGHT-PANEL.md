# Optional mouse flight panel

Open **Flight Console → Open Mouse Flight Panel** (ESDF), or launch with `--mouse-flight-panel`. Default keyboard flight is unchanged. **Arm** leaves the main engine off. **Engine toggle** latches forward propulsion at the displayed setpoint, with ±2.5 percentage-point adjustments. The pulse selector sets the duration for the translation and attitude buttons. Click the scene to aim; click **FIRE** separately to use the selected tool.

**CUT / SAFE** disables thrust and firing but is not a brake. In Acro, the ship continues to coast. Use lateral jets to adjust the trajectory or turn around and burn with the main engine to brake; there is no reverse main thruster. **Damp** engages Assisted mode. The simulation pauses in **Console**; re-arm after pausing or losing focus.

## Verification

- Godot 4.7.2 with Rapier3D 0.36.1: `godot --headless --path . --script res://tests/astromecha/mouse_panel_probe.gd` passed 16/16 on the Windows DevRig.
- Foreground native playtest on the 2600X DevRig: clicked to open, arm, aim and detach one chunk from the Anvil. Main-engine thrust at 50% accelerated to 7.1 m/s; Cut returned the panel to SAFE but ship inertia carried it into a collision. Recovered using Assisted, Align and a lateral pulse, then detached two further chunks from Cathedral. Total HUD count: 3 physical chunks (10,051.0 t). Left the session paused in the Flight Console with the engine off.
- Did not establish a sustained mining orbit inside 100 m. Test build only; not merged.

## Direct playtest: Cathedral

Mouse buttons only: arm, use side and vertical pulses to pass around the cut face, aim and Align onto a solid section, and fire once the driver is ready. In Acro, let the side pulse carry the ship across the face; use Assisted briefly if the closing rate starts running away. Use the range label correctly: an **aimed-surface** reading can be much shorter than an **object-centre** reading. Detached fragments may steal the selection, and shooting one can increase the chunk count without increasing mined parent mass.

The first continuation moved the live run's HUD from 3 to 19 chunks, including moving shots inside 100 m. These were partial arcs, not a complete lap. That was a manual mouse-panel session, not the test below.

## Separate scripted regression: Anvil (quarry)

Run from the checkout with Godot 4.7.2 and Rapier3D 0.36.1:

```sh
godot --headless --path . --fixed-fps 60 --script res://tests/astromecha/orbit_practice.gd
```

The pilot starts from the ordinary spawn. It submits constrained propulsion commands with no reverse thrust, no axial trim, and no transform or velocity writes. It uses the existing mounted-tool test aim interface rather than simulating mouse clicks. Flight guidance stays in this test script only; it adds no gameplay orbit assist.

Windows DevRig receipt: 360.06° in 95.78 simulation seconds, centre-relative radius 91.26–96.16 m, minimum tangential speed 5.996 m/s, 14 chunks, 6,750,931.56 kg detached, zero rejected commands. The script counts one lap only after entering the range and speed envelope, and exits nonzero if it exceeds 100 m during the lap, fails to detach material, rejects a command, or runs out of ticks.

### DevRig follow-up, same live session

Resumed with the mouse panel, flew more lateral and vertical passes, and cut material from the upper shoulder, lower rim and far side. HUD session totals advanced from 19 to 30 chunks and from 37,889.8 to 82,998.3 t excavated. That is +11 chunk events and +45,108.5 t on the session counter; some chunk events split existing rubble. Cathedral remains partially intact. Main off and simulation paused in Flight Console. No scripted commands were used on the live session.
