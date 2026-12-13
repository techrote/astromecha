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

## Evidence-driven reacquisition refinement

A separate native development continuation of the same generation released and
coasted for three contact-free seconds, then attempted a second approach in Manual.
It did acquire a real second grip, but its observed antecedent material-point
normal closing speed reached 0.687836 m/s. That experiment is adverse evidence,
not an admitted safe transit result. Finite link reactions had changed hull attitude
and an unchanged Manual approach could drive the pad into the face too quickly.

The corrected ordinary-input trajectory explicitly selects Acro after the isolated
coast, waits for finite angular stabilization, uses Q to recover a contact operating
attitude, and issues I stow/reach through the actual actuators. Low main thrust and
S/F plus Space/Z trim then reacquire contact. It returns to Manual before grip so
subsequent unpowered and isolated-coast predicates retain their intended meaning.
The corrected development experiment measured 0.099097 m/s maximum antecedent
normal closing speed, approximately 0.139 m/s hull speed at acquisition, and
0.104625 m/s pad-to-material relative speed in the bounded grip candidate. No
second scene reset, force increase, position assignment or velocity assignment
was used. These development results motivate a new exact-source native and Web
campaign; they are not a substitute for it.

The native physical probe is shared between `esdf_articulation_test.gd` and the
ordinary exported application hook `--astromecha-cumulative-smoke`, selected with
`--esdf-controls`. Its result marker is `ASTROMECHA_ESDF_ARTICULATION_RESULT`.
The browser continuation separately derives the first fresh force-bearing contact
after the isolated coast from retained fixed-tick telemetry and requires the same
0.25 m/s hull and 0.251 m/s antecedent normal material-point envelope.

## Recorded cumulative Standard corrective iteration

The first cumulative Standard recording on `cc54262181d563df19379a0f3b75a3ba65243166`
([run 49066198627, artifact 16656347599](https://github.com/techrote/astromecha/actions/runs/49066198627/artifacts/16656347599))
reached contact, grip, inhibited main engagement, unpowered hold, camera orbit and
pull, then failed to establish the required outward push within its eight-second
physical budget. Its retained first force-bearing contact also failed the existing
hull-speed gate: 0.260546 m/s, despite acceptable antecedent normal material-point
closing speed of 0.129053 m/s. Both failures remain identifiable.

This was consequential transverse approach momentum, followed by real one-anchor
swing. At grip the hull velocity was `(-0.066210,-0.213326,-0.119273)` m/s. Its y
position continued from -2.298 m at grip to -3.439 m during unpowered hold, -4.629 m
after pull and -5.643 m at the failed push. The hull pitched beneath its anchor.
The grip stayed valid, with approximately 6.7% rated load at the failed checkpoint;
shoulder torque was approximately 25% of its existing cap. The arm reference had
reached 5.42 m while actual reach was 5.134 m. Increasing joint authority or widening
the grip envelope would address neither the arrival error nor the intended pilot task.

The pilot had kept lateral/vertical keys down across several synchronous observation
and logging calls. The corrective trajectory bounds each ordinary input pulse,
observes its real command admission, releases the keys before further inspection,
and allows the physical nozzle spool to decay. Transverse requested speed is limited
to 0.04 m/s. The original pull/push success predicate and time budget are retained;
this correction is a new recorded experiment, not a retroactive pass for the old one.

The retained `9000b403` recoil failure was separately traced to near-surface aiming
geometry. A requested point far behind the rock projected onto a much nearer visible
surface outside the unchanged 35-degree mounted-tool arc. The actual camera and
muzzle rays both hit the correct material body, but the tool correctly refused to
fire. The pilot now first aims at the observed material plane along the physical
mount's hull-forward direction, and still requires an unclamped aim and actual
muzzle hit before firing. Tool limits and recoil physics remain unchanged.

New reach and acquisition requests now follow the flight controller's input-armed
state. A fresh O release remains available even while flight input is disarmed.
The arm focus guard discards stale queued reach/acquire commands rather than
executing them later when a held key is released. Existing real grip, finite
actuators and material-relative references continue to evolve physically. The
shared native probe exercises synthetic focus loss, blocked fresh requests,
clean rearming and explicit disarmed release in addition to the cumulative loop.

## Prompt mechanical release and synchronized evidence

The `8aadd15c976bac7cf299ba9993379666a88b33d7` historical Chromium contact case
([run 49067947063, artifact 16657173314](https://github.com/techrote/astromecha/actions/runs/49067947063/artifacts/16657173314))
passed controlled arrival, actual grip, hold and pull. Its push did establish
0.108634 m/s outward material-relative hull motion at checkpoint tick 3838.
However, photographing and repeatedly reading that state delayed the later check;
the assertion sampled 0.021866 m/s, and the failed checkpoint at tick 3954 measured
-0.024262 m/s. No release command had been sent. The original failure is retained.

The corrected pilot samples a consistent observation, uses a 0.09 m/s planning
margin for the unchanged 0.06 m/s minimum, releases the extension key and presses O
before screenshots or diagnostic reads. Its eight-second push budget is unchanged.
A source-matched native-tick check additionally requires an active grip and at least
0.06 m/s outward motion immediately before the recorded ordinary operator release.
That is an explicit stronger release-timing gate, not a retroactive upgrade of
historical results. Missing adjacent native samples or a non-operator release fail
this gate. Full-assembly separated-coast predicates remain unchanged.
