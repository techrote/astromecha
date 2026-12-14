# Camera clearance around the articulated craft

Continuous Firefox footage from application `8aadd15c976bac7cf299ba9993379666a88b33d7` exposed a cumulative presentation defect after mechanical push, release and free coast. The camera was clear at checkpoint `10b-actuated-clearance` (132.820 seconds on the browser clock, 24.187 m hull separation). At `10c-contact-free-coast` (136.516 seconds), camera separation had fallen to 3.496 m, obstruction fraction was 0.14454, and the conservative craft envelope crossed the near plane by 2.266 m. The frame consequently filled with the craft. This was an actual recorded usability issue, separate from the same run's later failed grip reacquisition.

The camera's native obstruction query excluded the hull RID but included its articulated rigid bodies. Those links share physical collision layer 1. A rotating released craft could therefore treat its own arm as an environmental obstacle and pull the view inside its hull. A native Rapier fixture reproduced this: a cast through the real configured upper link stopped at fraction 0.171355; the same cast reached fraction 1.0 after explicitly excluding only the viewed craft's three links.

The scene now supplies its current owned arm bodies to the camera. These are camera-query exclusions only: the physical collision layers, masks, constraints, material contacts and velocities remain unchanged. Independent layer 1 bodies, layer 2 material bodies and previous craft assemblies remain obstacles. Weak references remove destroyed bodies; camera initialization clears the old generation's exclusions.

The focused native regression passed all 11 checks using Godot 4.7.2 and Rapier3D 0.36.1. The existing camera obstruction-recovery and reset-path suites also passed. The complete source-matched native and browser campaigns remain mandatory before evaluator admission. Final continuous footage must verify the owner's visible camera result; these focused fixtures alone do not qualify it.

Original retained recording and synchronized telemetry: [Web campaign 49067947063](https://github.com/techrote/astromecha/actions/runs/49067947063), artifact `16656869597`, ZIP SHA-256 `e8330f70b81e99509ee0dc28e2862c8bc2425a148cc4096bd4964a6d22943a4e`. Original video SHA-256: `54a68ce3dae71db2e8f0593e4cc3f0fe01554b8ee19182c6d772adad3e07c4dc`. Clip positions estimated from browser clocks do not assert independently measured subframe video synchronization.

Focused native command:

```sh
Godot_v4.7.2-stable_linux.x86_64 --headless --path STAGED_SOURCE --fixed-fps 60 --script res://tests/astromecha/camera_owned_assembly_test.gd -- --legacy-controls
```
