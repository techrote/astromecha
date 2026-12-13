# Articulated contact laboratory

**Experimental / Draft / HOLD.** This candidate adds one real port arm to the
integrated camera/rendering application. The ordinary flight field remains the
initial launch. Open the flight console with **M** in Web or **Esc** natively;
choose an **Arm contact laboratory** course. **Backslash (`\`)** enters or resets
the selected course directly. Every course reset explicitly creates a new scene
and initial condition; it is not an in-flight braking action.

## First interaction

Choose **Compliant contact**. The 14-tonne assembly starts at rest, in manual
flight, facing a real excavatable asteroid. Press **U** to enable arm controls,
aim at a reachable part of the nearby face and press **I** to reach. The arm
extends with finite motors; a target beyond reach produces a visible range limit.
The reach request tracks that chosen material point as the asteroid or hull
moves. Mouse aim remains independent; pressing I again stows the arm. Gripping
hands the reference over to physical pull/push control.

Use a short main-engine pulse or fine forward translation to approach. Brake
before arrival. Start with residual speed **at or below 0.2 m/s**. Preliminary
unassisted contact tests found later hull impacts at 0.5, 1 and 2 m/s; the arm is
not a substitute for a deliberate retrograde burn.

When the pad establishes contact, **O** explicitly grips. The HUD reports why a
request is refused: range, surface, orientation, speed, cooldown or overload.
Leave the main engines disengaged. Hold **[** to pull/retract, then **]** to
extend and push. Give extension time to reverse any inward momentum. Press **O**
again to release. Retract briefly with **[** to clear the surface, then release
the key and coast. A released grip and a pad that is still touching the rock
are different states: real contact can continue exchanging momentum until the
arm is clear. Internal arm movement may change hull velocity while preserving
the momentum of the complete assembly.

## Provisional controls

| Input | Action |
| --- | --- |
| U | Enable/idle the arm control mode |
| I | Reach the aimed physical surface; press again to stow |
| O | Attempt grip, or release an existing grip even when arm mode is idle |
| [ / ] | Hold to retract/pull or extend/push through finite actuation |
| N | Select installed arm; the delivered player course initially has one |
| Backslash | Explicitly reset the selected arm course |
| M (Web) / Esc (native) | Flight console and visible course selection |
| K / L | Retained rendering profile / internal-resolution controls |

Mouse aiming, RMB camera orbit, LMB excavation, hull attitude, propulsion and
camera tether settings retain their integrated controls. The arm subsystem does
not allocate the number row or ESDF keys. For the current inherited flight layout,
W/Shift requests main thrust, B brakes, Z/S trims forward/back, A/D translates
laterally and Space/V (Web) or Space/Ctrl (native) trims vertically.

## Courses and interpretation

* **Compliant contact:** stationary, massive but fully dynamic asteroid.
* **Powered approach:** longer starting separation for main burn and retrograde braking.
* **Moving asteroid:** a slowly translating/rotating body for body-relative anchoring.
* **Free fragment:** a much lighter genuine material body; expect its motion and
  the mech's corresponding reaction to be obvious.

These entries construct initial conditions using the normal asteroid material,
collision and fracture implementation. The targets are never frozen anchors.
Grip capacity is finite. Supporting material removal releases the attachment;
unrelated excavation can preserve it after validation. A normal held grip permits
rotation and one-anchor swing; it is not a rigid orientation lock.

The physical link meshes are attached to their actual rigid bodies. The fixed
port placeholder appendage is hidden, and the starboard excavation tool remains.
The physical shoulder mount is authored at `(-3.05, 0.95, 0.05)` metres. The older
artwork marker `HP_shoulder_port` remains unchanged at `(-3.1, 0.05, 0)`; future
assets must use the mechanical configuration for joint placement and retain the
published visual hardpoint contract. Two-arm interfaces are present, but ordinary
two-arm presentation requires separate tool/hardpoint integration and evidence.

Use **Laboratory-batched** at 25% scale for extended hosted experiments. Inspect
**Standard** as well to judge the actual appearance. Hosted software-rendering
timings do not establish owner-machine frame pacing or subjective control feel.

This guide describes controls and the intended experiment. Consult the final
qualification register for demonstrated mechanisms, adverse results and exact
candidate identity; a runnable course alone is not a qualification claim.
