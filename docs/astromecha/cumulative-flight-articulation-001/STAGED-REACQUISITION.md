# Recorded cumulative reacquisition correction

The `8aadd15c976bac7cf299ba9993379666a88b33d7` cumulative browser candidate completed initial ESDF travel, real retrograde braking, bounded contact, grip, unpowered hold, camera orbit, pull, push, release and a continuously observed contact-free coast. Both Firefox recordings then failed the **second** contact approach. This is a later failure than the original articulated transit failure and the first cumulative push-reversal failure; those adverse campaigns remain separately identifiable.

The [Standard recording and synchronized observations](https://github.com/techrote/astromecha/actions/runs/49067947063/artifacts/16657072648) establish a geometric cause. The outer ZIP was independently downloaded and its SHA256 matched `6a8805d17e40f237acdbd223c4adf035ca7063e64cd0097c88985f5f33ff8acc`. The one-gigabyte observation document was parsed incrementally without changing the archive or game state. `staged-reacquisition-evidence.json` retains the compact measurements and corrective candidate identity.

| Measurement | Recorded result | Consequence |
|---|---:|---|
| Second approach started | Tick 9,399 | Same physical generation after release and coast |
| Initial pad distance along the surface normal | 1.723 m | The old planner selected its 60 s minimum budget |
| Shoulder error along the work plane | Approximately 5.1 m, predominantly vertical | The transverse correction needed a separate manoeuvre before spending the remaining axial distance |
| Old transverse speed request limit | 0.04 m/s | Even ideal travel could not recover 5.1 m in the axial-only 60 s plan |
| First new native pad force | Tick 10,144; antecedent material-point closing 0.434903 m/s | The existing 0.251 m/s contact-point predicate would fail even if grip were subsequently acquired |
| Available grip candidates | Zero in all 3,634 retained second-approach ticks | This was not a missed short-lived admission window |
| Final physical contacts | Pad edge and forearm | Contact existed, but the machine had approached with unsuitable arm geometry |
| Final pad reference distance from the work plane | 0.558 m | The unchanged 0.30 m grip admission distance correctly refused acquisition |

The velocity controller compounded this geometry error. It projected a combined inward and transverse velocity error onto lateral/vertical thrusters, even though ESDF has no axial RCS translation. When the hull was tilted, the unattainable inward component could cancel a necessary upward command. At tick 11,040 the old local-up error was only 0.000394 m/s, below the input threshold; projecting only the tangential motion gives 0.041797 m/s. Twenty retained one-second samples exhibited this masking. The corrected projection has essentially zero axial component.

The persistent first-contact receipt was investigated and excluded as the cause of this second approach: it retained tick 6,622, earlier than the second approach, and the pilot's current-contact flag became false again at ticks 12,075, 12,126 and 12,164. The evidence therefore does not support claiming that a stale first-contact flag permanently inhibited the engine in this particular failure.

## Corrective ordinary-input manoeuvre

Specialist pilot commit `cde8d77` changes only the recorded browser pilot. The correction was incorporated into application candidate `66d846aaf5e0f1c6cfada8bd97b9a7744b452ad1`, tree `70ee3df14a852c760a7836a8d82d4140be400ff3`, for fresh exact-source qualification.

The pilot first stows with I and preserves the outward momentum established by the mechanical push. Before a finite attitude slew, it requires seven metres of actual hull clearance, no native environment contact, a measured pad radius below six metres, bounded native joint error and a settled angular rate. A/G and C/V then turn the hull toward the actual work-plane normal through the existing Acro RCS; this avoids treating the oblique line of sight from below the face as a suitable contact attitude.

The pilot deliberately selects Precision with Tab and uses S/F and Space/Z to restore the working plane and arrest transverse motion, with the main engine off. The intended shoulder position lies 1.2 m above the selected material point along projected local up, matching the existing stowed arm geometry. Entry to the next reach requires transverse position error below 0.45 m, transverse speed below 0.035 m/s and hull attitude within five degrees of the material normal. A moving target is rechecked before extension. Only then does ordinary I extend the machinery and Shift command the low main-engine approach. The planner budgets transverse travel separately from axial travel and records each phase and control decision.

No transform, velocity, force limit, grip distance, collision shape or contact-speed predicate was changed. The initial approach still includes explicit Q alignment and the original main-engine/retrograde sequence. The new staging uses controls available to the owner and deliberately selected existing assistance. Its live outcome must be assessed from the new source-matched browser campaign; the geometric analysis and Python checks alone are not gameplay qualification.
