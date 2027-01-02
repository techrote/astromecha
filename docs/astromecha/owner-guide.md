# ASTROMECHA 001 — owner evaluation

Draft / HOLD. The purpose of this candidate is to evaluate operating the machine: acceleration, anticipation, close manoeuvring and excavation. Human enjoyment and owner-machine performance require your evaluation.

## Launch

Extract the whole portable archive into a normal writable directory. Run `000PLAY.bat` on Windows or `000PLAY.sh` on Linux. Keep the executable, PCK, native Rapier library and notices together. The portable package does not require Godot, Python or any development tools. If Linux extraction loses executable permissions, run `chmod +x 000PLAY.sh ASTROMECHA.x86_64` once.

Recommended first configuration: **Heavy industrial / Assisted**, camera-relative trim, independent mouse aim, camera distance 24 m, standard field density. The curated initial field uses seed 1701.

## First five minutes

1. Look at the Anvil ahead. It is approximately 56 m across; your rig is a fourteen-tonne piece of orbital machinery. The indicated target distance is to its reference origin, not a guarantee of surface clearance.
2. Hold **W** or **Shift** for about two seconds, then release. Watch actual main output, velocity and the travel-direction marker. Releasing thrust does not instantly stop the craft; assisted counterthrust is finite.
3. Hold **B** well before reaching the rock. At 10 m/s, ideal forward braking is already about 50 m before spool, rotation and control competition. A long burn in this short approach lane will carry you into the asteroid.
4. Use **Z/S**, **A/D** and **Space/Ctrl** for the slower adjustment thrusters. **Tab** cycles Manual, Assisted and Precision; **1/2/3** select them directly. Use Precision when close to a surface, and B when you need firm braking.
5. Aim freely with the mouse. Hold F or use the arrow keys only when the tool is outside its wider physical arc. **LMB** fires the heavy impact driver; **G** selects the lower-energy excavation pulse. Work different exposed regions, watch the removed surface and give physical fragments room to move.
6. Reposition around your debris and approach Needle Gate to the right. Pass between its pillars, or head towards the Cathedral and Iron Crown landmarks.

## Controls

| Control | Action |
|---|---|
| W / Shift | Momentary main propulsion |
| Mouse wheel | Camera zoom; optional retained main throttle in console |
| Z / S | Fine forward / reverse RCS |
| A / D | Port / starboard RCS |
| Space / Ctrl | Dorsal / ventral RCS |
| Mouse | Independent free tool aim; no hull or camera rotation |
| Arrow keys | Direct hull pitch / yaw commands |
| Hold F | Explicit finite alignment toward the aimed point |
| Q / E | Roll |
| B | Finite braking and stronger attitude recovery using the same RCS |
| RMB | Independent camera orbit; release to keep view |
| R | Recenter camera behind hull; does not reset the body |
| C | Centre aim cursor only |
| LMB | Fire arm-mounted tool |
| G | Switch impact driver / excavation pulse |
| T | Select the aimed or nearby reference object |
| Y | Toggle target-relative damping |
| Tab, or 1 / 2 / 3 | Cycle, or choose Manual / Assisted / Precision |
| F1 | Control reference |
| F3 | Engineering diagnostics |
| F9 | Start / stop performance capture |
| Esc | Pause and open / close the flight console |

Controller mappings and sensitivity options are in the in-game control reference and [detailed controls document](controls-and-first-flight.md). Controller support has executable input checks; physical controller ergonomics remain owner evaluation.

## Meaningful differences

Manual preserves drift when inputs are released. Assisted suppresses unwanted translation and rotation using available RCS, while letting a main burn build velocity. Precision reduces adjustment authority and command rate without a physical speed clamp. Translation and rotation assistance can be toggled independently. Target-relative damping uses the selected body's translational velocity; it is not an automatic docking or surface-positioning system.

The three physical loadouts differ in mass, inertia, propulsion and spool. Ordinary controls now request more responsive finite turning torque, selectable in the console; the orientation-independent centred view and quiet dark background are the defaults. Changing one explicitly respawns the mecha at the safe initial point. Existing asteroids and fragments remain unless you also request a field-density reset.

| Loadout | Mass | Main acceleration | Lateral acceleration | Reverse braking |
|---|---:|---:|---:|---:|
| Heavy industrial | 14 t | 4.0 m/s² | 0.4 m/s² | 1.0 m/s² |
| Orbital general purpose | 10 t | 6.5 m/s² | 0.8 m/s² | 1.5 m/s² |
| Survey / interception | 6.5 t | 8.0 m/s² | 1.5 m/s² | 2.0 m/s² |

These are authored maximum straight-line values at full actuator output, before spool or competing torque requests. The stopping display is an optimistic current-attitude estimate, not a collision-avoidance guarantee.

## Excavation and debris

Fracture removes actual asteroid cells and transfers them into independent collision bodies. You can reposition to work another exposed region, or continue firing into a detached chunk obstructing the muzzle ray. Eligible chunks subdivide into four pieces of their existing volume, up to two refinement levels. Material below that scale remains physical. The field admits at most 1,024 material cells. Chip pulses accumulate local damage before detachment and use less recoil; the initial Anvil face takes five chip hits in the qualified specimen.

The significant-fragment limit is 96. If capacity is reached, the HUD reports it and the field retains material. No distant-fragment deletion creates a misleading performance result. Use an explicit field reset in the console to start again.

## Capture performance

Press F9, fly and excavate for at least a minute, then press F9 again. Use **Open captures folder** in the flight console to find the JSON report and its CSV. Captures normally appear under `%APPDATA%\Godot\app_userdata\ASTROMECHA\captures` on Windows and `~/.local/share/godot/app_userdata/ASTROMECHA/captures` on Linux. Each report includes source identity, backend, hardware description, frame distributions, physics processing time, body/fragment counts and draw-call observations. Menu pauses and the first active second are excluded from the frame summary; the CSV retains startup samples. A failed write is reported explicitly.

For the intended Windows 11 / TITAN RTX evaluation, set the window to 1920×1080 or maximize it. Record normal play and sustained destruction separately if you want to compare them. Hosted software-rendering and accelerated headless captures are functional evidence; they do not predict your GPU throughput.

## Useful feedback

Describe the loadout, mode and density; whether main thrust feels consequential; whether braking is predictable; whether precise adjustments remain responsive; whether recoil lets you work comfortably; whether new fracture surfaces and fragments are readable; and whether the camera remains comfortable during roll and poor manoeuvres. Include the F9 report for pacing problems.

The ordinary collision tests cover representative compound geometry at 5, 20 and 40 m/s. They do not qualify every opposing dynamic pair, high-speed impact or long-duration angular trajectory. Severe tumbles can require sustained B recovery or an explicit loadout respawn. See `QUALIFICATION-NOTES.md` for the retained backend limitations.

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
