# Material-relative physical grip

Status: experimental / Draft / HOLD. The grip is a bounded, compliant point attachment between a real arm pad and a real material body. It is one part of the physical articulated assembly. It neither repositions the hull nor assigns a launch velocity. Native/browser qualification of the final application is recorded separately from the specialist development experiments archived beside this document.

## Mechanical and service contract

`gameplay/astromecha/arms/physical_grip.gd` is a `Node3D` service. Add it to the live world, then call `configure(arm, options)`. The arm supplies these public members and methods:

| Arm contract | Meaning |
| --- | --- |
| `end_effector: RigidBody3D` | The actual physical pad receiving the grip force. |
| `pad_local: Vector3` | The pad's contact face in its rigid-body frame; the present arm uses `(0, 0, -0.32)` metres. |
| `outward_local: Vector3` | Pad outward/reach direction; present arm uses local forward. |
| `hull: RigidBody3D` | Hull excluded from the pad's acquisition query. |
| `shoulder_world()` | Actual physical reach origin. |
| `reach_limit_m()` | Authored mechanical reach bound. |
| `get_bodies()` | Arm members excluded from their own acquisition query. |
| `set_gripped(bool)` | Changes actuator intent/state without moving physical links. |

The grip offers `refresh_candidate()`, `try_acquire()`, `release(reason)`, `anchor_world()`, `snapshot()`, and automatic fixed-step `step(delta)`. Explicit laboratory calls and the automatic physics process share a solver-tick fence, preventing duplicate force delivery. Acquisition returns an explicit `{accepted, reason}` receipt. The optional aiming argument to `refresh_candidate` confers no attachment authority: the query always begins at the actual pad.

The current attachment has free relative rotation. There is no rigid orientation lock, wrist teleport, or hidden world anchor. Its torsional capacity is explicitly zero. Translational force at the pad still creates real lever-arm torque on both bodies; those torques are reported. This supports one-anchor swinging and avoids overconstraining a future second arm. A future rotational clamp would require a separately bounded equal/opposite torque service and its own qualification.

## Authored capacities and acquisition

| Property | Initial value | Role |
| --- | ---: | --- |
| Translational stiffness | 30,000 N/m | Final engaged pad stiffness. |
| Damping | 2,400 N·s/m | Dissipates relative point motion. |
| Delivered force cap | 26,000 N | Absolute bound on the applied force pair. |
| Tensile capacity | 22,000 N | Pulling the pad toward the supporting surface. |
| Compressive capacity | 26,000 N | Surface reaction pushing the pad outward. |
| Shear capacity | 15,000 N | Tangential attachment loading. |
| Acquisition envelope | 0.30 m | Maximum actual pad-to-hit distance. |
| Acquisition relative speed | 1.25 m/s | Maximum speed of the two bodies at the contact point. |
| Minimum normal alignment | 0.30 | Dot product between surface normal and inward pad direction. |
| Maximum grip error | 0.75 m | Immediate separation failure. |
| Overload dwell | 0.12 s | Sustained over-capacity demand causes release. |
| Reacquisition delay | 0.40 s | Prevents repeated attach/detach chatter. |
| Engagement duration | 0.15 s | Stiffness rises progressively after acquisition. |
| Latch power cap | 9,000 W | Bounds work introduced while building spring stiffness. |

These are experimental mechanical settings, not a blanket safe approach envelope. In particular, the maximum permitted acquisition speed is not a promise that a heavy, poorly aligned mech can safely land at that speed. The arm and contact campaigns retain their separate residual-speed outcomes.

The ray begins at the actual contact pad, with only a 3 cm retreat to handle collision-margin overlap. It extends only through the bounded acquisition envelope. It queries physical collision bodies, excludes the chosen arm and parent hull, and stops at the first obstruction. Other arm bodies or ineligible surfaces cannot be ignored merely because the camera points through them. A deeply embedded pad with no valid surface normal is rejected.

Acquisition checks an actual rigid body, surface normal, bounded distance, relative point velocity, actual shoulder-to-contact reach, and supporting material. Frozen bodies are rejected by this initial implementation; even the massive reference asteroid remains dynamic. An ordinary tagged rigid object may opt in using `grippable`, `grip_id`, and `grip_generation` metadata, but its generation change releases conservatively because it cannot prove material continuity.

## Force, angular momentum, and compliance

Let the physical pad anchor be \(a\), the material anchor be \(b\), and define

\[
e=b-a,\qquad p=(a+b)/2,\qquad u=v_a(p)-v_b(p).
\]

The pad receives \(F\) at the common virtual contact point \(p\), and the target receives \(-F\) at the same point. The aggregate requested wrench therefore has

\[
\sum F=0,\qquad \sum \tau_O=p\times F+p\times(-F)=0.
\]

Using the common point matters for tangential damping. Applying an arbitrary damping vector at the two separated anchors introduces the unwanted couple \((a-b)\times F\). The initial analytic sweep measured up to 844.7 N·m from that separated-anchor formulation; the common-point pair has zero analytic residual. This is an algebraic property of the requested wrench, not a claim that the complete native solver has zero angular-momentum error.

For the instantaneous central elastic force \(ke\), moving the application point along the line between the anchors leaves its torque unchanged. The common-point damper has power \(-c\lVert u\rVert^2\). The runtime also reports force offsets, each body's transmitted torque, pad/target centres, actual requested and delivered force, relative velocity, constraint error, and body identities.

The first explicit damper was unstable for a light target under a small tangential disturbance. Translational mass alone was insufficient: the pad's off-centre lever arm considerably lowers its effective point mass. The correction uses the full three-dimensional inverse effective mass

\[
W=(m_a^{-1}+m_b^{-1})I-[r_a]_\times I_a^{-1}[r_a]_\times-[r_b]_\times I_b^{-1}[r_b]_\times,
\]

where the inertia tensors are in world coordinates and each \(r\) is measured from its body's centre of mass to the common point. The local backward-Euler Kelvin–Voigt request is

\[
F_*=[I+(c\Delta t+k\Delta t^2)W]^{-1}
\left[ke-(c+k\Delta t)u\right].
\]

The delivered vector is then limited to the authored 26 kN capacity. This is a force calculation; no body velocity is replaced by the predicted velocity. The predicted relative velocity is retained for the implicit damper's diagnostic work estimate. Changing body orientation, collision response, finite force clipping, and native constraint integration remain observable numerical effects.

Latch engagement does not instantly invent the spring energy associated with a finite acquisition gap. Stiffness ramps toward its authored value. The ramp's increment satisfies

\[
\Delta E_\text{latch}=\tfrac12\Delta k\lVert e\rVert^2\le P_\text{latch}\Delta t.
\]

Actual delivered pair work uses mean native generalized velocity immediately before and after the force transaction, retaining each delivered force's original lever arms. The pinned Rapier wrapper delivers `apply_force` as an immediate `force * last_delta` impulse. Sampling its completed work before the later arm motors and contact solver avoids attributing those mechanisms' work to the grip. This also captures acceleration from rest, which a pre-impulse sample alone misses. Each wrench exposes `delivered_pair_work_j`; the running sum is `total_pair_work_j`. Latch work, estimated damper work, force-clipping work, and strain discarded on release are separate fields. The mechanical system is actively powered and dissipative; total mechanical energy conservation is not its acceptance predicate.

## Material custody and release

An asteroid's solver frame can rotate when its principal inertia axes change. Its centre of mass can move during excavation. The grip therefore stores the anchor and contact normal in the asteroid's authored material/hull frame, plus its stable body identity, actual instance identity, supporting cell ID, and geometry generation.

On a generation change, the grip tests the supporting cell's actual convex half-spaces and exposed faces. It does not use the asteroid convenience query's nearest-cell fallback as proof that material exists. Removing an unrelated cell preserves the anchor when the supporting cell and surface still exist. Removing, transferring, refining away, or invalidating the supporting material releases the grip. Comprehensive migration to a newly created fragment is intentionally deferred. A fresh body carrying a similar label is not accepted as the old attachment.

Every active step validates body and arm existence, queued deletion, membership in the live scene, identity, generation, and dynamic state before applying force. Invalid support, a removed end effector, a removed arm, a frozen body, excessive separation, or sustained overload retires force authority. Weak references cannot become new attachments after a reset.

Release clears attachment authority and records the reason. It does not set linear or angular velocity. Any existing pad/rock collision remains a real collision after latch opening. Consequently, a player may still exchange momentum while the pad is touching or extending. The clear-coast experiment explicitly retracts after release, confirms loss of contact, and only then measures free assembly momentum.

A second material-lifecycle correction arose in the complete loop: an initially stationary massive asteroid permitted automatic sleep. After release, low-speed native sleep discarded its acquired momentum. A successfully manipulated body now retains `can_sleep=false` until its ordinary world/reset lifecycle removes it. This changes solver sleep policy, without assigning velocity. A dedicated three-second low-speed release regression verifies that the momentum carrier remains dynamic past the sleep timeout.

## Development experiments and retained adverse evidence

The archived reports and their hashes are indexed in `grip-development-evidence.json`. They are specialist development observations; they do not replace final-source application or browser qualification.

The first explicit-damping campaign passed 259 of 260 checks. Its 180 kg free spherical pad attached to a 45 kg target, then developed approximately 6 m/s tangential relative motion under a 25 N lateral load and overloaded. The implicit effective-mass correction passed the same campaign. Both the original report and a source overlay whose three files match the original staged source hashes are preserved.

The first corrected standalone campaign has 267 passing checks. It covers analytic wrench balance, finite force, acquisition validity, duplicate attachment, unrelated excavation, support removal, body deletion, release, overload, reacquisition hysteresis, target mass ratios 0.25/1/10/10,000 relative to the 180 kg fixture, and the low-speed sleep regression. This fixture is distinct from the articulated arm's authored 100 kg pad. The later recoil/work audit extends this to 285 passing checks by measuring immediate native force-pair linear momentum, angular momentum, and kinetic work at three target masses; see `grip-recoil-work-audit.md`.

The complete mechanism campaign uses the authored 14,000 kg assembly, real 100 kg pad, bounded arm motors, native angular limits, and actual material bodies. Each case performs hold, pull, a measured lateral perturbation while attached, push, release, physical retraction to clear contact, and coast. The three cases are a 400 t asteroid, a 5.2 t fragment, and a translating/rotating 400 t asteroid. All 50 checks passed in the development replay.

| Observation | Massive asteroid | Fragment | Moving/rotating asteroid |
| --- | ---: | ---: | ---: |
| Target mass | 400,000 kg | 5,200 kg | 400,000 kg |
| Closed linear momentum maximum residual | 0.0247 N·s | 0.0097 N·s | 0.0572 N·s |
| Final continuous contact-free coast | 6.23 s | 7.58 s | 6.22 s |
| Contact-free assembly momentum maximum drift | 0.0069 N·s | 0.0049 N·s | 0.0137 N·s |
| Instantaneous linear/angular release discontinuity | 0 / 0 | 0 / 0 | 0 / 0 |

The initial complete-loop report has four retained failures. It released a massive-anchor push before the physical actuation had reversed the preceding pull momentum, mixed node and native velocity publication phases when summing momenta, and exposed the massive-body sleep loss after release. The replay allows the finite extension to produce outward momentum, samples all bodies' native velocities consistently, and retains the manipulated target as an awake momentum carrier. No launch velocity was injected, and no force or momentum predicate was weakened to manufacture a pass.

The complete native system still has measurable world angular-momentum residual. The limited-joint development cases recorded tens of N·m·s; the archive contains the actual values. A separate diagnostic with pad/target collisions disabled reduced some standalone residuals, indicating a contact contribution, while large moving-body conditioning remained observable. Product arm/environment collisions stay enabled. Analytically balanced requested wrenches must not be reported as exact native angular conservation.

## Reproduction and extension boundary

Stage the committed application using the repository's authenticated runtime tools. On that stage, run:

```text
Godot_v4.7.2-stable_linux.x86_64 --headless --fixed-fps 60 --path STAGE --script res://tests/astromecha/arms/grip_test.gd -- --report=grip.json
Godot_v4.7.2-stable_linux.x86_64 --headless --fixed-fps 60 --path STAGE --script res://tests/astromecha/arms/arm_grip_test.gd -- --report=arm-grip.json
Godot_v4.7.2-stable_linux.x86_64 --headless --fixed-fps 60 --path STAGE --script res://tests/astromecha/arms/recoil_test.gd -- --report=arm-recoil.json
```

The final application runner must authenticate the source and backend, retain the full reports, and reject script errors rather than relying only on process exit status. `--diagnostic-no-contact` is a separately labelled standalone control experiment, not a gameplay qualification switch.

Supported foundations are body-relative compliant attachment, finite grip capacity, material-lifecycle retirement, torque transmission through physical offsets, pulling/pushing reactions, and release preserving instantaneous motion. Future rotational clamps, fracture-attachment migration, two-arm load sharing, fatigue, damaged end effectors, or gripping other mechs can build on the same service boundary. They require their own physical and gameplay evidence.
