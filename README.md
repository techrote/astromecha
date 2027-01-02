# ASTROMECHA

Operate a heavy, legless orbital mecha in a genuinely three-dimensional asteroid field. Commit to main thrust, anticipate braking, align an arm-mounted impact driver and detach real mass-bearing chunks from the surrounding rock.

**Cumulative flight and articulation 001 — Experimental / Draft / HOLD.** This branch integrates ESDF propulsion management, physical articulated contact and grapple locomotion with the established camera and rendering profiles. See [owner controls and operating loop](docs/astromecha/cumulative-flight-articulation-001/OWNER-GUIDE.md) and the [authenticated integration record](docs/astromecha/cumulative-flight-and-articulation-001/INTEGRATION.md). No ASTROMECHA mainline merge is authorised.

## Play the cumulative evaluator

The selected application, exact qualification and delivery links are recorded in [PR #11](https://github.com/techrote/astromecha/pull/11) and the [continuation manifest](docs/astromecha/cumulative-flight-and-articulation-001/continuation.json). Until that manifest records completed live verification and selection, the public IO selector remains the previous evaluator. A CI export alone is not a qualified publication.

The ordinary industrial spacecraft starts in **ESDF / Acro**, with inertial translation and a real port arm. **Shift** toggles main-engine engagement; **E/D** adjust the retained throttle. **S/F** provide lateral thrust; **Space/Z** provide vertical thrust. **A/G** yaw, **W/R** roll and **C/V** pitch the hull. Hold **X** for physical retrograde alignment, then deliberately engage the main engine for braking; hold **Q** for target alignment. The **mouse independently aims**, **LMB** fires, **RMB** orbits, **RMB+W/R** rolls the camera, **T** toggles hull-attitude camera lock, and the wheel changes camera rest distance.

**U** enters arm operation, **I** requests reach/stow, **O** grips/releases actual material, and **[ / ]** pull/push through finite mechanical actuation. Flight and independent mouse input stay available in arm operation. A live grip visibly inhibits main propulsion and passive flight assistance yields to the mechanical constraint. Release does not restart the engine; a fresh **Shift** action is required. In the industrial field, **;** requests an experimental [contact punch](docs/astromecha/contact-rack.md) while in arm mode.

**Tab** selects Acro, Manual, Assisted or Precision. **M** (Web) or **Esc** opens the flight console; **H** (Web) or **F1** shows controls. The console retains camera, assistance, rendering, target/tool and arm settings, explicit contact courses, an articulated ordinary field and an arm-free comparison. The historical integrated flight preset is explicitly selectable. Loadout, course and field changes are visible resets of initial conditions.

Portable archives contain the complete native application. Extract the full folder and run **000PLAY.bat** on Windows or **000PLAY.sh** on Linux. No separate engine or development installation is required inside the portable product. Native source launchers acquire the authenticated development runtime instead.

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
