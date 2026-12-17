# Optional mouse flight panel

Open **Flight Console → Open Mouse Flight Panel** (ESDF), or launch with `--mouse-flight-panel`. Default keyboard flight is unchanged. **Arm** leaves the main engine off. **Engine toggle** latches forward propulsion at the displayed setpoint, with ±2.5 percentage-point adjustments. The pulse selector sets the duration for the translation and attitude buttons. Click the scene to aim; click **FIRE** separately to use the selected tool.

**CUT / SAFE** disables thrust and firing but is not a brake. In Acro, the ship continues to coast. Use lateral jets to adjust the trajectory or turn around and burn with the main engine to brake; there is no reverse main thruster. **Damp** engages Assisted mode. The simulation pauses in **Console**; re-arm after pausing or losing focus.

## Verification

- Godot 4.7.2 with Rapier3D 0.36.1: `godot --headless --path . --script res://tests/astromecha/mouse_panel_probe.gd` passed 16/16 on the Windows DevRig.
- Foreground native playtest on the 2600X DevRig: clicked to open, arm, aim and detach one chunk from the Anvil. Main-engine thrust at 50% accelerated to 7.1 m/s; Cut returned the panel to SAFE but ship inertia carried it into a collision. Recovered using Assisted, Align and a lateral pulse, then detached two further chunks from Cathedral. Total HUD count: 3 physical chunks (10,051.0 t). Left the session paused in the Flight Console with the engine off.
- Did not establish a sustained mining orbit inside 100 m. Test build only; not merged.
