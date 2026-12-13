# Cumulative articulation and approach integration

Experimental / Draft / HOLD. The finite physical arm and grip implementations are
retained from the authenticated articulation donor. No pose, velocity, mass,
collision, force-capacity, or grip-admission predicate is changed by this correction.

## Retained adverse transit diagnosis

The source-matched `84938c5e2ca44097db875e91146876d1a978cc52` browser transit
from Web run [49062009803](https://github.com/techrote/astromecha/actions/runs/49062009803)
failed with `ordinary approach did not establish a bounded valid pad contact`.
Its original [artifact 16654297954](https://github.com/techrote/astromecha/actions/runs/49062009803/artifacts/16654297954)
remains authoritative adverse evidence.

At the retained `04-retrograde-braked` checkpoint, physics tick 1270, the hull
velocity was `(0.098613888, 0.007865150, -0.114869371)` m/s. Total speed
0.151596606 m/s satisfied the old scalar cutoff but left consequential transverse
motion. The hull position was `(1.718237, -0.901766, 6.723482)` m; its port shoulder
had moved to `(-0.255136, -0.213823, 9.140096)` m. The arm was already extended
during the main burn and had transmitted real reaction torques into the hull.

Only one further 70 ms Z translation pulse was recorded during the subsequent
90-second approach. No lateral or vertical correction addressed the measured
cross-track error. By the failed checkpoint the hull had reached x=8.533405 m
and the pad x=2.988235 m, while the tracked material point remained around
x=-3.091069 m. All 6,335 active candidate observations reported `no_contact`.
The pad did briefly transmit real contact force (peak 182.781923 N), but a pad
corner touching material is distinct from the centre-ray bounded grip envelope.
The finite reach and grip conditions correctly remained consequential.

This is a trajectory and attitude problem, not evidence that the grip requires
unlimited authority or a larger acquisition range. The new pilot is an explicitly
ESDF trajectory with stowed machinery for main travel, a physical X retrograde
turn, an explicitly engaged main braking burn, deliberate return to an operating
attitude, transverse trim, and subsequent material-relative reach. Its recorded
budget follows observed distance divided by the selected low approach speed;
it does not simply repeat the failed W/B/Z pilot with a longer timeout.

## Ordinary application and preset behavior

The ordinary ESDF heavy industrial craft now includes one real physical port arm.
The complete assembly remains 14,000 kg: 12,800 kg hull and 1,200 kg physical links
and pad. Other hull profiles remain unchanged. The historical `--legacy-controls`
launch and its original native tests retain the arm-free comparison. The console
also offers explicit normal-field resets with or without the arm; these are new
initial conditions, never in-flight loadout or momentum changes.

ESDF Acro remains the initial mode both in ordinary flight and the arm courses.
Historical arm courses explicitly selected with legacy controls retain Manual.
The owner may change flight mode deliberately during mechanical operation.
The cumulative pilot chooses Manual before the held and released coast experiments
so their zero-external-wrench predicates apply to the complete physical assembly.

## Browser pilot and native coverage

`ESDFArmPilot` consumes the public `propulsion_management`, arm, camera and material
observations. It issues actual keyboard/mouse inputs. The pilot never invokes a
game setter or writes physical state. S/F and Space/Z are the only transverse
translation keys; main travel and braking use retained E/D setpoints and Shift
engagement; X and Q request physical attitude slew. B and historical Z axial trim
are absent. Existing W/B/Z arm scenarios explicitly select the historical preset.

The native `esdf_articulation_test.gd` exercises the ordinary input adapter and
records the cumulative physical coupling: default assembly mass, preserved Acro,
stowed main travel, inertial coast, retrograde acquisition and main burn, ordinary
reach, force-bearing contact preceding grip, bounded material-point arrival,
unpowered hold, real-grip engine inhibition, finite pull/push, deliberate release,
and complete-assembly contact-free momentum conservation. Its headless mouse
adapter is identified separately from recorded actual browser capture.

An exploratory native run passed 27 checks on a development stage at 13 December
2026 04:18 UTC. First force-bearing hull speed was 0.142379925 m/s; antecedent
normal material-point closing speed was 0.116423614 m/s. A deliberate push produced
0.060685888 m/s outward motion. The subsequent continuously observed free coast
changed complete-assembly momentum by at most 0.004157565 N s. This development
stage had explicitly copied changed source files and is not final-source release
qualification. Final qualification must rerun the committed integrated source.
