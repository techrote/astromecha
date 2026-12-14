# ASTROMECHA Cumulative Execution Recovery 003

Status: **Experimental / Draft / HOLD**. No ASTROMECHA mainline merge is authorized.

## Recovery checkpoint

The frozen application remains `c7fd71462d4ecb0adbf6f0c077793787b9263646` (tree `31f0ee407eb83311a4ed968da652d5898380f741`). Recovery work changes the browser qualification pilot only; it does not alter ASTROMECHA runtime physics, controls, rendering or application code.

At intake PR #11 remained at `f9f57057cdea7ea9c8cc7bfb5f29988934c7a952`, native qualification was green, and Web run 49079139050 was complete at **34 PASS / 2 FAIL / 0 ACTIVE**.

### Recovered predecessor/concurrent work

Commit `0087c4845ecdd0735a94e973f165ff4aae19c302` appeared on the recovery branch after intake: **Make world aiming robust to pointer-lock stroke warping**. It is retained. It replaces one large world-aim stroke with bounded closed-loop ordinary mouse corrections and requires fresh exported cursor observations. No aim, pose or target setter is introduced.

### Firefox Standard root cause

Artifact 16662545320 was re-authenticated at SHA-256 `d0f6cef99fb4e93b02419c07bb5e8b649ef4badc46431ecd08545a481ceb7db8`.

The final finite anchored-attitude manoeuvre completed, but the subsequent pointer-locked mouse transport did not converge. The requested screen point was approximately `(1054.0, 990.5)` from an observed requested cursor near `(711.3, 891.3)`; the failure checkpoint instead reported approximately `(1423.8, 1036.8)`. The tool ray still identified the material body but remained physically arc-limited. This is a pilot input-transport failure, not evidence that the 35-degree mounted-tool arc should be widened.

The recovered `0087c484` correction closes the ordinary mouse loop in <=96 px game-space steps, using fresh browser observations for up to ten corrections.

### Chromium accelerated root cause

Artifact 16661104186 was re-authenticated at SHA-256 `3365735e537bc04f0a0516bbd5c49932890703cf8d9ad1aa28821c04e880bb36`.

The strict postcapture gate is valid and remains unchanged. It found the **first** native force-bearing return contact at tick 23,773 with:

- hull speed 0.2764209 m/s,
- preceding hull speed 0.2785054 m/s,
- maximum antecedent normal closing speed 0.2604934 m/s,
- complete retained native ticks.

That contact genuinely exceeded the 0.25 m/s envelope even though the later grip checkpoint was slower.

The browser trace shows why: closing speed progressed from about -0.035 m/s at tick 21,860 to +0.067 m/s with the 2.5% engine engaged at tick 21,970, then +0.199 m/s at tick 22,050; by the next observed cut state at tick 22,114 the physical closing speed had reached about +0.272 m/s. The browser pilot had crossed its old .105 m/s cut point between observations and the real spool tail completed the overshoot.

The recovery correction keeps all application physics and acceptance thresholds unchanged. On **reacquisition only**, the ordinary pilot now cuts at 0.06 m/s closing or 0.14 m/s hull speed and does not relight until closing is below 0.02 m/s. The original first-contact native scan remains authoritative.

## Qualification disposition

The prior 33 noncumulative jobs and Firefox accelerated cumulative job remain retained exact-application evidence. A new focused recovery campaign must run **Firefox Standard, Firefox accelerated and Chromium accelerated** against the unchanged authenticated `c7fd7146…` Web export using the corrected harness. No publication or IO selection is permitted before that campaign and independent evidence review succeed.
