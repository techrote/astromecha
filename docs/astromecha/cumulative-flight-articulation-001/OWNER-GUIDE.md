# Cumulative spacecraft evaluator

**Experimental / Draft / HOLD.** This branch integrates the ESDF propulsion and
physical-arm donor lineages. Qualification and publication state are recorded
separately; this guide does not imply that an unfinished candidate is admitted.

The normal launch uses **ESDF / Acro**. The heavy industrial spacecraft carries
one physical port arm; the starboard mounted excavation tool remains independent.
The console also exposes an explicit arm-free field comparison and the historical
integrated flight layout. Each field/course selection visibly resets the physical
initial condition. It is not an in-flight braking command.

## Opening the evaluator

On Windows, extract the complete portable ZIP and run **000PLAY.bat**. Keep the accompanying executable, libraries and resources together. The Web link is selected only after the qualification and live-verification gates pass.

Fresh settings default to ESDF / Acro. If an existing installation retains an explicitly selected comparison preset or flight mode, choose **ESDF propulsion management** and **Acro rate / inertial translation** in the flight console.

## Flight and mechanical controls

| Input | Action |
| --- | --- |
| Shift | Toggle main-engine engagement. Repeated key events cannot retrigger it. |
| E / D | Increase / decrease the retained throttle setpoint. Each fresh press steps 2.5 percentage points; holding past 0.20 seconds then adjusts at 35 points/second. Works in standby and while engaged. |
| S / F | Port / starboard manoeuvring thrust. |
| Space / Z | Up / down manoeuvring thrust. |
| A / G | Yaw. |
| W / R | Roll. While RMB is held these roll the camera only. |
| C / V | Pitch. |
| Q | Deliberately align the free-flying hull with the independent aiming direction. Grip disables this automatic alignment. |
| X | Request physical retrograde attitude alignment; Shift separately authorises the braking burn. |
| Tab | Cycle Acro, Manual, Assisted and Precision. |
| Mouse / LMB | Independent aim / operate mounted tool. |
| RMB / wheel | Spherical camera orbit / camera rest distance. |
| T | Full hull-attitude camera lock. |
| U | Enable or idle the arm-operation mode. Flight and mouse control remain available. |
| I | Reach toward the aimed physical surface, or stow. |
| O | Attempt physical grip or release. Release remains available with arm mode idle. |
| [ / ] | Pull/retract or push/extend through finite arm actuation. |
| N | Select an installed arm; this evaluator operates one arm. |
| Backslash | Explicitly reset the selected arm course. |
| M in Web / Esc natively | Flight console. Opening it disengages the engine. |
| H in Web / F1 natively | Control reference. |
| J in Web / F3 natively | Physical diagnostics. |
| P in Web / F9 natively | Performance capture. |
| Backspace | Centre independent aim. |

The arm keys are provisional. They preserve the number row for future equipment
and leave all primary flight keys available. U distinguishes arm-operation intent;
it does not convert the flight keys into machinery controls. The current brackets
and U/I/O arrangement still involves reaching across the keyboard. A left-side
chord or remapping panel is an open ergonomics question, not an undisclosed change
to the experimental flight layout.

## Suggested operating loop

Begin in the ordinary field, or use **Powered approach** in the console for a
repeatable starting position. Keep the arm stowed during travel. Adjust E/D in
standby, engage with Shift, then disengage deliberately and watch inertial coast.
The first 0.20 seconds of an E/D hold preserve its single fresh-press step; only
time beyond that onset contributes continuous adjustment. This gives short taps
a predictable fine step while retaining deliberate sustained adjustment. Engine
engagement still ignores key-repeat events and requires a fresh Shift press.
Start deceleration early: hold X, allow the actual hull to turn, then engage with
Shift for the retrograde burn. Releasing thrust leaves a real spool tail. An
inhibited or automatically cut engine requires a fresh deliberate engagement.

The HUD's **IDEAL BURN** component includes the complete configured assembly mass,
including the physical arm. Allow additional distance for turning and spool
response, and check the actual retained setpoint before engaging. The earlier
`66d846a` application's hull-only advisory and its correction are retained in the
[source-specific advisory record](ADVISORY-LIMITS.md).

Use Q and independent aim to restore a mechanical working attitude. Trim with
S/F and Space/Z while watching target-relative motion; a low forward speed alone
does not establish a safe approach if the craft is drifting sideways. The arm's
exploratory initial contact envelope is at most 0.25 m/s hull speed and bounded
normal contact-point velocity. Arrive more slowly when learning the controls.

Enable arm operation with U, aim at nearby material and use I to reach. Actual
pad contact precedes O grip admission. The arm HUD explains rejected acquisition:
reach, surface, orientation, speed, cooldown or overload. A visible aiming reticle
alone cannot attach the craft to a remote point.

With the main engine disengaged, observe an unpowered hold. Select Manual when
isolating mechanical momentum, then pull with [ and push with ]. Give the finite
actuator time to reverse momentum before releasing O. Retract briefly to clear
the surface. A released grip may still have real pad contact; free coasting begins
when the complete assembly has separated. Reacquire deliberately after physical
transit, then independently aim and excavate with LMB. Removing supporting
material may legitimately retire the grip.

While gripping, ESDF inhibits main-engine engagement, Q/X alignment and passive
translation/angular assistance. Explicit S/F, Space/Z and A/G, C/V, W/R remain
finite physical controls. If the independent mounted tool is out of its 35-degree
arc, use manual yaw/pitch to bring material into its working direction while the
arm reacts physically. Apply opposite attitude input to arrest rotation; changing
to Acro alone does not damp a gripping assembly. Precision reduces manual
authority and can help with this deliberate adjustment. Re-aim with the mouse and
verify the tool is ready before firing. Restoring Manual before release permits
an unpowered whole-assembly coast.

For the return approach, stow the arm and recover a clear working position first.
Face approximately along the surface normal. If separation is still increasing,
use a deliberate low inward main burn to arrest that outward motion while clear
of the surface, then cut the engine and allow its spool to decay. Use S/F and
Space/Z to bring the shoulder back beside the intended contact point and arrest
sideways drift. A rotating asteroid changes the local surface motion even when
its centre moves slowly; follow the actual contact region as you position.
Precision is available as an explicit pilot-selected mode for this manoeuvre.
Keep the main engine in standby during this positioning phase. Once aligned,
make the slow inward approach and reach again. A low hull speed does not imply
a low pad speed while the arm is still moving, so allow the reach to settle.

Orbit with RMB to inspect the port links and tool interaction. Radial camera
following remains selectable. Release, clear the surface and resume inertial
flight. The historical W/B layout can be selected in the console for comparison;
those controls are not ESDF reverse thrust or universal braking.

## Evidence and interpretation

The cumulative browser laboratory records the entire loop continuously after one
explicit initial course selection. Ordinary keyboard/mouse events, native fixed
tick observations, physical contact receipts and source/runtime identity accompany
the footage. Firefox accelerated, Chromium compatibility and Standard-rendering
trials remain distinct. Strict uninterrupted rendering qualification is separate
from sessions containing legitimate console/focus pauses.

Hosted software rendering does not establish owner TITAN RTX performance or
subjective comfort. Use the exact application identity in the qualification
manifest and compare the preserved previous immutable evaluator when evaluating
feel, readability and camera motion.

## Historical predicate correspondence

The contact (Firefox, Chromium and Standard), moving-body, fragment, swing and
recoil browser cases explicitly select the historical integrated preset. Their
ordinary-input and physical predicates remain applicable and unchanged. The
transit case now explicitly selects ESDF: it uses stowed travel, deliberate
retrograde turning/main braking, material-relative trim and delayed reach. Its
first physical contact, bounded arrival, unpowered hold, pull/push and isolated
whole-assembly coast gates remain intact. The repeated donor W/B transit failure
remains retained adverse evidence and is not relabelled as passed.

The new continuous cumulative case adds an actual second acquisition after
release and physical transit in the same scene generation. Independent green
historical cases do not substitute for this complete ESDF operating loop.
