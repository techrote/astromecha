# Flight Director Queue v1

Session-only, local, and one leg per **Continue**. This is the first implementation of the [flight-director design](FLIGHT-DIRECTOR.md). The queue does not call an API, send screenshots, control the camera or tools, or automatically begin another maneuver.

## Use it

In **Play ASTROMECHA Flight Director Practice.cmd** on the DevRig (or the normal isolated evaluator), open **Flight Console → Open Mouse Flight Panel → Autopilot routines → Open flight queue**. While the queue is open, the controls on the left **add** a leg instead of starting it. Set the parameters, lock a reference for target-dependent legs, and add the legs in the order you want. The right-side list allows moving a selected pending leg up/down, removing it, or clearing pending legs. Added legs retain their own settings. To change one, remove it and add a new leg with the desired values. The queue holds at most eight pending steps.

The first **Continue** launches just the first leg. On completion the right panel says **Leg done. Continue for next.** Queue edits do not overwrite the active maneuver. The next leg validates the current ship generation, reference lock and physical entry conditions when you click **Continue**. Locking again (even the same body) invalidates earlier legs bound to the prior lock. For those legs, re-lock and add a new leg. A queue item stores centre range rather than safe surface clearance; the pilot still chooses a clear path.

**STOP / SAFE** cuts movement demand and disarms the upcoming steps. It leaves them visible for review. **Re-arm** permits a future **Continue**, not immediate motion. Pausing or returning to manual flight also disarms the queue. Neither a success nor an abort cancels momentum on its own; use **Match body** or **World brake** intentionally when needed. The queue never fires. The existing manual FIRE button remains separate.

## Visible DevRig proof, 17 December 2026

Native Godot 4.7.2 / Rapier3D 0.36.1 in the balanced-loadout cyan-beacon scene. The beacon moved at 1.50 m/s. The tested order was:

| Explicit Continue | Leg | Observed terminal result |
|---|---|---|
| 1 | Match beacon velocity | 0.000 m/s relative |
| 2 | RCS stand-off to 53 m centre | 52.912 m; 0.073 m/s relative |
| 3 | 20° horizontal arc, 53 m requested, 3.0 m/s | 51.173 m; 2.941 m/s relative |
| 4 | Match beacon velocity | 0.102 m/s relative |

The arc's exit was still a coast. After about 9.3 s spent between those last two legs, the range was 59.259 m when Match started, up from 51.173 m at arc exit. Good reason to show remaining drift prominently at a handoff; **Continue** is not a position hold.

The observed UI test also moved Match ahead of Approach, added and removed a pending World Brake while the active approach continued, rejected the stale lock after Re-arm + Continue, and kept the next leg pending after STOP. All four successful legs and the interrupted leg acknowledged zero movement demand. After UI polish, a second visible check edited a distance field without disarming a waiting queue, retained independent 53 m and 49 m values, and logged the explicit **manual_stop** on the first while the 49 m leg stayed pending.

On DevRig the launcher writes `flight-director-practice.log`. Copy a run's log elsewhere before launching another if you want to compare it. Run `python tools/astromecha/flight_queue_audit.py <log>` to verify the specific four-leg demonstration plus STOP and stale reference controls. This audits the event ledger, not geometry or frame timing. For the receipt failures, an incomplete chain does not get credit. No browser/controller test, automated next-leg policy, arbitrary route planner, or Terra linkage is claimed.

## Local interface boundary

`director_queue.gd` is a typed reducer with copied leg parameters, stable leg IDs, monotonically increasing queue revision and bounded pending rows. It never sends a ship command. The local rig inspects the head, rechecks authority, starts the existing routine and records the admission in the same synchronous operation. The regular physics loop remains the sole propulsion writer. Logs distinguish explicit starts, finished legs with neutral demand and admission, and refused requests. This version has no inter-process transport, remote observation lease, external model, or arbitrary executable input. Those are separate work, starting with a read-only observation adapter and an offline proposal corpus.

## Coast handoff (experimental follow-up)

The queue now separates **Ended** from **Now** once a leg finishes. Ended is retained until the next finished leg; Now is a fresh read against the same reference, not the old end reading. The panel shows centre range, signed radial speed (positive means opening), and sideways speed. It only shows range change when both observations refer to the same session, ship generation and lock. Re-locking the same body intentionally invalidates the comparison. Centre range is not surface clearance. A neutral demand accepted by the command interface does not stop a coasting ship.

The local `get_director_handoff()` accessor returns detached data. `FLIGHT_QUEUE` started/finished events also include the observation, exact leg options, session, lock revision and observed physics tick. The started observation's queue revision is sampled **before** admission; the containing event's revision is **after** admission. The ship's normal recheck and explicit **Continue** remain authoritative; terminal and preview values do not admit or issue commands. The tick is the physics counter observed at the read, not a screenshot or render timestamp. No capture, remote bridge, freshness lease, model call, automatic braking or automatic advance is introduced.

The historical in-game route above is the source for the observer's 51.173 → 59.259 m synthetic fixture. This increment's isolated Godot test checks opening sign, sideways speed, immutable terminal evidence, identity and order mismatch, missing/non-finite readings and unknown clearance:

```sh
godot --headless --path . --script tests/astromecha/director_coast_test.gd
```

That command exercises only the read-only observer. It is not a new visible DevRig route, a Rapier qualification, or a clearance guarantee. Run the ordinary visible flight before treating this build as an evaluated pilot interface.
