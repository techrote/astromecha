# ASTROMECHA

Independent three-dimensional spacecraft physics and spaceflight game. This is the recovered ES-PHYSICAL-001 engineering demonstrator, not a copy of the later Entropy Station 2D game. Creative direction, progression and final artwork remain open.

## Start the 3D demonstrator

Windows x86-64: install Python 3.11+ and Git, clone this repository and run **000PLAY.bat**. Linux x86-64: run **./000PLAY.sh**. Internet is required for the first authenticated Godot/Rapier dependency download. These are source launchers, not portable prebuilt executables. They stage a disposable project outside the checkout and explicitly launch the 3D spacecraft laboratory. For a Compatibility-renderer comparison, pass `--compatibility` to the launcher. The raw Godot project intentionally retains the donor bootstrap scene; do not use editor F5 as a substitute for staging the Rapier runtime.

Direct command:

    python tools/physical/run_lab.py --engine 4.7.2-stable -- res://scenes/laboratories/physical/spacecraft_lab.tscn

Controls: WASD translation, Space/Ctrl lift, arrows pitch/yaw, Q/E roll, Shift brake, Tab assistance, Enter dock, T tow, Y reel, H hatch, 1–5 vessel, K nozzle damage, M fixture module, R reset, F1 help. See [full laboratory guide](docs/physics/spacecraft-laboratory.md).

The [historical expedition](docs/physics/owner-evaluation.md) remains separately accessible via `python tools/physical/run_lab.py --engine 4.7.2-stable`. It is an engineering reference, not the new game's prescribed gameplay.

## Recovered systems

Six-degree-of-freedom force-based propulsion; five physically differentiated hulls; assisted and inertial flight; finite energy and thruster spool; mass/COM/inertia, crew, docking, towing, winching, hatches and modular attachment. EVA, planar adapters and original engineering tests are retained as donors, not a requirement to make ASTROMECHA planar.

## Provenance and qualification

Original source: [ES-PHYSICAL-001](https://github.com/techrote/ENTROPY-STATION/pull/1), commit `d8ffd76e46248f51ccffbf2d2e2f374ec29ae956`, tree `2ee8ad6636bf8766c001bd63aed931f2b9ddea06`. [File-level custody ledger](docs/provenance/source-import.json) records every original blob and relocated historical files. Original CI workflows are archived rather than enabled unchanged. The original project settings and owner documents remain preserved under docs/provenance/upstream.

Original donor results do not qualify this repository. Known dynamic opposing collision/CCD, angular momentum and magnetic-support defects remain open. Godot 4.7.2 and stock Rapier 0.36.1 are the historical reference; Godot 4.8 is not admitted. No physical owner performance or playability acceptance is claimed.

## Development

Read [AGENTS.md](AGENTS.md) and [initial development brief](docs/design/ASTROMECHA-000.md). Keep physics tests and adverse evidence intact. No public project licence or release permission is implied; see LICENSE_STATUS.md and THIRD_PARTY_NOTICES.md.
