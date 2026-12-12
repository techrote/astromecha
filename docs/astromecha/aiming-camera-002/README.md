# ASTROMECHA — aiming and camera characterisation 002

Experimental / Draft / HOLD. No mainline merge or public evaluator replacement.

## Source and experiment

Owner-tested public reference: `a00f12ead806594a924a041309519d0175f00865`
(tree `daf1df79c5fc4e35c578b319a3876f22b6d2a4e4`). The live evaluation link was
observed redirecting to this exact source during intake on 12 December 2026.
The cloud review browser lacked WebGL2; its source check is not gameplay evidence.

Working application/laboratory donor: PR5 `6411963e37bcfe6dccbb51a844449921f3b35374`,
with PR3 final results `98ac0a6a44d94f0c19807efd6e9c4bb1b527d1b8` cherry-picked as
documentation. This avoids newer unqualified Web-platform audio/focus adaptations.

Published immutable instrumentation-only reference: `816b75099bdc54089ccfd51d8979886b6f2e4904`.
It is tree-identical (`b4893e9d97b3b00ff20a025410eca66ce4537268`) to local
checkpoint `9cd58a7bfb706960d410485189433a2469cb92cc`. Git CLI lacked push
authentication; verified trees were published through the connected GitHub integration.
It retains the old G alignment and clamped camera exactly. The later candidate
adds only explicit control and camera experiments, using unchanged physical
propulsion, mass, recoil, Rapier and asteroid custody authorities.

## Controls

| Input | Meaning |
|---|---|
| Mouse | Independent aiming in every flight mode |
| F | Hold alignment by default; toggle preference available in console |
| G / LMB | Change tool / fire the physical mounted tool |
| Arrows; Q/E | Hull pitch/yaw; hull roll |
| RMB | Unrestricted local-axis quaternion orbit, retained on release |
| RMB + Q/E | Camera-only roll; no simultaneous keyboard hull roll |
| R | Smooth acquisition of full hull attitude lock; unlock preserves view |
| Wheel | Camera/tether rest distance |
| M (Web), Esc (native) | Pause and complete settings console |

Manual attitude input and deliberate orbit cancel alignment, requiring a fresh
F action. Focus loss, pause, recovery and reset clear activation. No saved setting
restores an active alignment latch or camera lock. The ordinary HUD reports actual
alignment activation separately from error and FREE/ACQUIRING/LOCKED camera state.

F+R retains one world target; deliberate mouse movement updates it. The HUD
reprojects that target and the physical muzzle uses the same requested point.
Real obstructions still receive the first intersection. Off-screen retained aim
inhibits firing with an explicit notice. No camera movement supplies physical force.

## Camera comparison

Rigid remains startup default. Console presets are rigid, radial elastic, and 3D
elastic follow-centre; exact hull lock uses axial elasticity. Settings expose
rest distance, response frequency, damping ratio and displacement bound.
Initial experiment: compare rigid against radial at 2 and 3.5 rad/s, damping1,
maximum displacement3m, rest distance24m. The analytic sweep is in
[camera-design-and-sweep.md](camera-design-and-sweep.md). Human comfort is unaccepted.

## Evidence and qualification

The original donor+documentation snapshot `8f0ac940f6b20736ed569a604fe7374ec66cb9d2`
passed all8 native suites /533checks on local Godot4.7.2+Rapier0.36.1.
A development overlay passed30 new real-Rapier input/integration checks. Its old
presentation test initially failed1 of62 because a previous console test had
saved optional toggle mode. The hold test now explicitly selects hold;62/62
passed on replay. The adverse log is retained. These development overlay checks
are not source-matched evaluator qualification; the hosted workflow provides that.

16 analytical laboratory tests and62 preserved Python tooling tests pass.
Camera geometry/spring fixtures are explicitly mathematical/presentation fixtures,
separate from actual application physics and ordinary-browser input evidence.
The immutable instrumented reference exported locally successfully, without a
browser-qualification claim. Actual campaign outcomes and artifact links are
recorded in the continuation manifest after retrieval and inspection.

## Measurement boundaries

See [high-frequency observation contract](../high-frequency-observation-002.md). Physics, render completion,
DOM input arrival, engine input observation and browser rAF have distinct clocks.
The laboratory uses buffered read-only observations and ordinary keyboard/mouse
input only. `?lab=0` disables the high-frequency observer. A visible marker permits
video-to-browser-clock alignment with measured uncertainty, never an assumed
frame-accurate claim. Pixel marker and physical shot receipts remain distinct.

## Continuation

The mission002 workflow exports immutable references and each candidate separately,
then retains compact reports and continuous720p recordings as separate artifacts.
The current public evaluation build remains selected. Mission003 should build on
measured defects and the preserved ordinary-input pilot, not expand to other games.
