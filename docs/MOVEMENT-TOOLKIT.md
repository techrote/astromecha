# ASTROMECHA movement practice toolkit

Three small maneuvers for the **ASTROMECHA game**. Each computes one command per physics tick. The normal ship command path still owns actuation. None picks targets, fires, teleports, writes velocities, or attaches to the live UI. The standalone practice runners start fresh scenes; they do not take over an open flight.

- **Circle strafe** (`circle_strafe.gd`): signed partial or full arc about a point or body in the supplied plane. A tilted/vertical normal lets you move over/under a rock. This is one plane at a time, not arbitrary sphere coverage. The script does not hold exactly the configured radius: corridor, entry conditions and timeout all matter. A discontinuous centre/offset aborts rather than adding false arc progress.
- **Velocity match** (`velocity_match.gd`): damp world velocity to zero or match a supplied reference. Use `max_throttle=0` for lateral RCS only, with no turn; it cannot remove an axial error in that mode. With main enabled the script turns before burning forward against the error. It never requests reverse. This does not hold a position.
- **Planar step** (`planar_step.gd`): translate sideways/up/down relative to the starting hull axes and settle at the offset. Positive X is starboard; positive Y is up. No main engine, axial demand, or turn command. Stops if the craft leaves the starting plane or attitude envelope. Caller configures offset, max speed and timeout.

## Run on the DevRig

On the existing isolated test build, paste this in Windows PowerShell. On a repo checkout, point `$p` to the project root and `$g` to the Godot console executable. Use the native Rapier build for comparison.

```powershell
$b = Join-Path $HOME 'Downloads\ASTROMECHA-Flight-Panel-20261217'
$p = (Get-ChildItem -LiteralPath $b -Directory -Filter 'astromecha-*' | Select-Object -First 1).FullName
$g = Join-Path $b 'engine\Godot_v4.7.2-stable_win64_console.exe'
& $g --headless --path $p --fixed-fps 60 --script res://tests/astromecha/velocity_match_run.gd -- --self-test
& $g --headless --path $p --fixed-fps 60 --script res://tests/astromecha/velocity_match_run.gd -- --offset=3,2
& $g --headless --path $p --fixed-fps 60 --script res://tests/astromecha/velocity_match_run.gd -- --seed=retro
& $g --headless --path $p --fixed-fps 60 --script res://tests/astromecha/velocity_match_run.gd -- --seed=lateral --throttle=0
& $g --headless --path $p --fixed-fps 60 --script res://tests/astromecha/velocity_match_run.gd -- --reference=1,0,-1.5
& $g --headless --path $p --fixed-fps 60 --script res://tests/astromecha/velocity_match_run.gd -- --seed=arc
& $g --headless --path $p --fixed-fps 60 --script res://tests/astromecha/circle_strafe_run.gd -- --point=0,0,180 --normal=1,0,0 --radius=85 --speed=3 --arc=45
```

Exit codes: 0 completed, 1 stopped without completing, 2 invalid configuration. The practice travel cap is measured from the start of the active maneuver, not along its cumulative path; on a cap breach the runner cuts demand rather than guaranteeing a physical stop. The orbit runner separately supports an explicit `--mine` scenario; the movement modules and the other runner never fire.

## Share or combine the modules

1. Give one maneuver at a time the axes it needs. Arm explicitly; sample current generation, reference, relative velocity and orthonormal hull basis on each physics tick. Use world SI metres, velocity in m/s, and pass the actual fixed delta.
2. Use `start(...)`, `step(...)`, `stop(...)` and `neutral()`. Add command sequence/generation at the caller, then submit via normal game admission. Reject, lost reference, respawn, focus loss or manual takeover must clear the old demand. Never send an old generation's output to a replacement body.
3. At the end of an arc, submit neutral first. If braking is wanted, explicitly give the next tick to velocity match. A neutral handoff is not a brake: inertia and spool-down remain. Treat the settling threshold as approximate, not a rigid constraint, and schedule a fresh maneuver if the reference changes.
4. None of this avoids obstacles. Choose an empty corridor, keep braking space, and keep aim/tool input separate from movement. No live flight panel wiring has been installed.

## Measured on the 2600X DevRig

Godot 4.7.2, native Rapier3D 0.36.1, industrial loadout, fixed 60 Hz. Times are simulation time (orbit rows report time once tracking; others report active maneuver time).

| Trial | Result |
|---|---|
| Vertical 45° at 3 m/s, requested 85 m | 45.006°, 76.13–82.26 m while tracking, 20.57 s |
| Horizontal 45° at 8 m/s, requested 85 m | 45.004°, 87.45–90.99 m while tracking, 8.62 s |
| Over-tight ±2 m corridor, 60 s deadline | Stopped on timeout at 44.15°; not a completed run |
| Flip and retro-burn after forward pulse | 4.01 → 0.107 m/s, 11.52 s, 30.61 m max displacement; first main burn after 6.93 s |
| RCS-only cancellation after lateral pulse | 0.588 → 0.119 m/s, 4.00 s, 0.84 m displacement, zero main ticks |
| Nonzero reference velocity | 1.803 → 0.089 m/s relative error in 4.08 s |
| 45° arc → neutral → drift cancel | 45.021° arc, then 4.02 → 0.112 m/s in 8.25 s over 16.53 m |
| Match travel cutoff at 2 m | Asked to stop at first sampled crossing (2.059 m), still moving at 4.57 m/s; no reverse or main ignition after the cap |
| Planar +3 m/+2 m | Finished 0.087 m from target in 8.65 s |
| Planar −2 m/−1.5 m | Finished 0.080 m from target in 7.75 s |
| Zero offset | Refused; no maneuver |
| Existing explicit mining lap after continuity change | 360.061°, 91.26–96.16 m, 14 chunks, zero command rejects |

All successful rows had zero rejected commands. Standalone checks: 20/20 strafe and 25/25 match/planar. These are controlled trials, not all-profile bounds or a camera/UI evaluation. In the separate live manual pass a port pulse in Acro showed residual drift; Assisted cut it back without main thrust. The live test was left paused and disarmed.
