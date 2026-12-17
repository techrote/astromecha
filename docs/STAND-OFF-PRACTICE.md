# ASTROMECHA: RCS stand-off practice

This experimental in-game routine closes a **short** gap to a specified distance from the centre of a locked reference. It aligns a controllable plane before moving, uses only side/up RCS, and settles before relinquishing propulsion. It may turn the hull broadside, so re-aim separately for a mining pass. It does not avoid obstacles, estimate the physical surface or dock, or guarantee a stop after an abort. Keep actual clearance clear and use the movement tools one at a time.

## Run it visibly

On the DevRig, open **Play ASTROMECHA Stand-off Practice.cmd** next to the evaluator launchers. Elsewhere run the project visibly, e.g. `godot --path . --script res://tests/astromecha/moving_reference_drill.gd -- --cross-drift=0.10`. The preset seeds a balanced loadout and a cyan beacon once in an empty sector. Normal flight afterward uses the same controls and physics as the game; there are no velocity or transform writes in the routine.

Open **Mouse Flight Panel → Autopilot routines**, aim at the blue sphere, and **Lock aimed body**. With the beacon around 61 m from the ship, leave the stand-off at 53 m and click **Approach (RCS)**. Watch Aligning → Closing → Braking/Settling and the difference between absolute and target-relative speed. Use **Match locked body** first if the UI reports **Match Velocity First**. At an abort, STOP has already removed movement demand, not residual motion; assess distance and velocity and brake explicitly as appropriate. Never auto-advance after a corridor refusal.

Start requirements: centre range 1–30 m outside the requested stand-off, relative speed ≤0.25 m/s, and a live reference. The pilot samples previous offset and velocity to reject discontinuous references. It keeps a narrow out-of-plane guard and progressively reduces closing demand before the guard boundary or the target distance. It stops when the in-plane target and centre range are each within 0.16 m and relative speed is within 0.08 m/s for half a second. Default speed is 0.65 m/s, configurable from 0.25–1.2 m/s through the local script, with a 75 s deadline. The small cross-drift case selects a lateral control plane containing its existing velocity error, rather than ignoring the component left outside RCS authority.

The visible drill records initial and final relative/world speed, stand-off target, min range during the routine, peak relative speed, peak main *demand*, and terminal reason. Read it with `python tools/astromecha/flight_drill_score.py <log> --stand-off`. The scoring gate deliberately checks the complete result rather than inferring success from a low speed or a pretty flyby. No automatic queue transitions or Terra integration were added. See the [flight-director plan](FLIGHT-DIRECTOR.md).

## DevRig foreground results

Godot 4.7.2 with native Rapier3D 0.36.1, balanced loadout and a translating 1.50 m/s beacon. Values at terminal sample, not a persistent hold after it ends.

| Run | Min/arrival radius | Exit relative speed | Peak relative speed | Peak main demand |
|---|---:|---:|---:|---:|
| Corrected alignment, initially comoving | 52.912 m | 0.073 m/s | 0.650 m/s | 0 |
| Final version, 0.10 m/s seeded cross-drift | 52.917 m | 0.075 m/s | 0.650 m/s | 0 |

Times 18.78 s and 19.32 s. The first, looser version aborted at 55.734 m with 0.852 m/s residual velocity; coasting before the explicit match carried it inside the intended stand-off. A subsequent near-boundary abort at ~53.1 m still did not earn completion. Keep these negative receipts: an abort is not a safe arrival. The final seeded case was resolved by aligning the controllable plane with both the approach and the existing cross-drift. No dynamic target acceleration or nearby debris qualification.

Visible refusal controls: no reference (button disabled); 27 m requested from ~60.8 m (outside entry range, no thrust); in-range entry with ~1.40 m/s relative speed (Match Velocity First). The log scorer distinguishes both recorded successes from the first aborted run. No shots fired in these stand-off trials.
