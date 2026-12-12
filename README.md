# ASTROMECHA

Operate a heavy, legless orbital mecha in a genuinely three-dimensional asteroid field. Commit to main thrust, anticipate braking, align an arm-mounted impact driver and detach real mass-bearing chunks from the surrounding rock.

**Camera and aiming experiment 002 — Draft / HOLD.** This is an independently playable development candidate, not an owner-accepted release. No mainline merge is authorized.

The owner-tested [public reference](https://techrote.github.io/astromecha/evaluation/) is unchanged. This branch contains a separately identifiable research candidate; see [experiment controls and evidence](docs/astromecha/aiming-camera-002/README.md).

## Play the portable evaluator

Use the separately labelled Windows or Linux experiment archive linked from [research PR6](https://github.com/techrote/astromecha/pull/6) and its **ASTROMECHA native qualification and portable evaluators** workflow on `research/aiming-and-camera-characterisation-002`. Check the archive's source identity against the selected experimental candidate in the [continuation manifest](docs/astromecha/aiming-camera-002/continuation.json). Extract the complete `ASTROMECHA` folder. On Windows, run **000PLAY.bat**; on Linux, run **000PLAY.sh**. The portable product includes its native runtime and requires no Godot, Python or development environment installation.

Start with **Heavy industrial / Assisted**. **W / Shift** requests main thrust; **B** brakes. **Z/S**, **A/D** and **Space/Ctrl** provide fine translation. The **mouse independently aims**, **arrows** pitch/yaw the hull, and **Q/E** roll it. **F** deliberately aligns the hull (hold by default, optional toggle); **G** changes tool and **LMB** fires. **RMB** orbits freely through every direction; **RMB+Q/E** rolls only the camera. **R** toggles exact hull attitude lock after smooth acquisition. **Tab** changes flight mode, **F1** explains controls, **Esc** opens the flight console, and **F9** records frame and physics timing. See the [owner guide](docs/astromecha/owner-guide.md). In the Web evaluator use **M** for the console, **H** for help, **J** for diagnostics, **P** for capture and **V** for descending trim.

The normal launch enters the asteroid field directly. The flight console retains camera, sensitivity, controller, assistance, physical loadout and field-density settings. A loadout change explicitly respawns the craft; a density change explicitly regenerates the field. Neither is a hidden in-flight momentum edit.

## What is physically represented

The native 3D craft has one Rapier rigid-body authority, authored mass and inertia, two main engines and twenty-four positioned RCS nozzles. Inputs are admitted on physics ticks; assistance uses the same finite actuators. Main propulsion is substantially stronger than ordinary lateral and vertical adjustment.

Asteroids are deterministic assemblies of convex solid cells. A hit transfers the actual struck material into separate rigid bodies, updates the remaining parent's mass and collision geometry, and exposes the newly opened interior. Repeated excavation and disconnected material islands are handled. A bounded fragment limit retains material instead of silently deleting consequential debris.

The original mecha is built from replaceable low-poly components. Visual geometry, collision shapes and mass properties are separate. The [Blender integration contract](docs/astromecha/assets-blender-integration.md) describes coordinate conventions, mount names and future mechanical attachment interfaces.

## Source development

The root project starts the ASTROMECHA-native scene at `scenes/astromecha/asteroid_run.tscn`. Source launchers **000PLAY.bat** and **000PLAY.sh** require Python and Git and acquire pinned dependencies into a disposable stage. The similarly named launchers **inside a portable archive** run its native executable directly.

```sh
python tools/astromecha/runtime.py --allow-dirty
python tools/astromecha/runtime.py --prepare-only --stage /absolute/empty/stage
python tools/astromecha/qualify.py --stage /absolute/empty/stage --output /absolute/evidence
python tools/astromecha/package_evaluator.py --output /absolute/fresh/delivery
```

Packaging requires a clean selected source commit by default. A preflight may use `--allow-dirty`; its provenance remains explicitly dirty. Final Windows qualification runs the extracted native Windows application on Windows, including the ordinary main scene and actual input/tool interfaces. Hosted rendering and headless timings do not establish owner-machine 60 FPS or human control feel.

## Recovered source and limits

The exact recovered foundation is `bffbec9367ed7c1b5cc8e444d320a2b7406580be`. Original donor: [ES-PHYSICAL-001](https://github.com/techrote/ENTROPY-STATION/pull/1), commit `d8ffd76e46248f51ccffbf2d2e2f374ec29ae956`, tree `2ee8ad6636bf8766c001bd63aed931f2b9ddea06`. The [file custody ledger](docs/provenance/source-import.json) and historical tests, laboratories and adverse evidence remain preserved. ASTROMECHA gameplay lives under `gameplay/astromecha`, `presentation/astromecha` and `scenes/astromecha`.

The historical laboratory remains available through `python tools/physical/run_lab.py --engine 4.7.2-stable -- res://scenes/laboratories/physical/spacecraft_lab.tscn`. Its docking, towing, crew and dual-domain systems are reference modules, not additional authorities in the asteroid game.

The product uses **Godot 4.7.2 / stock Rapier 0.36.1**, loaded and checked at runtime. No built-in-physics fallback is presented as Rapier qualification. The inherited opposing dynamic CCD/contact and angular-momentum adverse cases remain separate from the new bounded gameplay tests. Read [qualification and limitations](docs/astromecha/qualification.md) before treating this candidate as a general physics qualification.

Read [AGENTS.md](AGENTS.md) and the [mission interface contract](docs/design/ASTROMECHA-001-contracts.md) before modifying it. See `LICENSE_STATUS.md` and `THIRD_PARTY_NOTICES.md`; no public project licence or production-release permission is implied.
