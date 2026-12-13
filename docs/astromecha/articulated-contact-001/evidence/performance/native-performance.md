# Native arm performance and two-point bracing

Clean source `787f491570073159f72aab64457545925c61e546`, tree `cc947d4b8a2dfa78a7ad700c87ab81d2e196604b`. **146/146 checks passed.**

The measured native step is the entire authenticated Rapier `space_step` call. Controller work and body-state query synchronization are timed separately. Automatic stepping of this isolated laboratory space is disabled; a 60-step displacement witness verifies exactly one second of actual inertial motion and excludes duplicate or omitted steps. No native binary was rebuilt or patched.

Each variant used a 14 t total mecha assembly plus the same 400 t movable box fixture. Free cases put the face clear of the arm; grip cases place it in the real pad acquisition envelope and include actual native contact. The same finite sinusoidal extension intent drives every installed arm. Each of three repetitions discards 180 warmup steps and records 1,200 steps at a 1/60 s simulated timestep. Case order alternates to expose host scheduling effects.

| Assembly | Native step p50 | Controllers p50 | Query flush p50 | Complete p50 | Complete p95 | Complete p99 |
|---|---:|---:|---:|---:|---:|---:|
| 0 arm(s), 0 grip(s) | 0.082 ms | 0.000 ms | 0.007 ms | 0.092 ms | 0.133 ms | 0.190 ms |
| 1 arm(s), 0 grip(s) | 0.101 ms | 0.072 ms | 0.013 ms | 0.190 ms | 0.278 ms | 0.371 ms |
| 2 arm(s), 0 grip(s) | 0.147 ms | 0.121 ms | 0.012 ms | 0.299 ms | 0.377 ms | 0.490 ms |
| 1 arm(s), 1 grip(s) | 0.154 ms | 0.142 ms | 0.015 ms | 0.319 ms | 0.411 ms | 0.560 ms |
| 2 arm(s), 2 grip(s) | 0.168 ms | 0.242 ms | 0.015 ms | 0.438 ms | 0.566 ms | 0.818 ms |

Medians of separately measured components need not sum exactly to the median of their combined duration. Native-step timing includes the public call boundary and native pipeline work; complete timing includes those calls and query synchronization, while benchmark state extraction and report construction run outside measured intervals.

| Assembly | Native p50 increment over zero arms | Complete p50 increment over zero arms | Maximum complete step |
|---|---:|---:|---:|
| 0 arm(s), 0 grip(s) | 0.000 ms | 0.000 ms | 3.027 ms |
| 1 arm(s), 0 grip(s) | 0.019 ms | 0.098 ms | 3.172 ms |
| 2 arm(s), 0 grip(s) | 0.065 ms | 0.207 ms | 13.834 ms |
| 1 arm(s), 1 grip(s) | 0.072 ms | 0.227 ms | 6.340 ms |
| 2 arm(s), 2 grip(s) | 0.086 ms | 0.346 ms | 4.750 ms |

## Bounded two-point bracing witness

Two independently simulated arms acquired two distinct points on the same movable body. Both compliant grips remained engaged through every 23-second warmup-plus-excitation run. This is a laboratory-only extension check, not a qualified two-arm player mode.

The two-grip runs retained maximum joint separation **0.311 mm**, maximum grip error after warmup **147.883 mm**, and maximum closed-system linear momentum residual **0.030027 N·s**. Angular momentum residual was observed at **4.273138 kg·m²/s**; this bounded observation does not broaden the existing general native contact qualification.

The two opposing arm assemblies retained at least **4.917 m** of separation along the instantaneous hull X axis. This conservative calculation projects every physical box, expanded by its collision margin, on that axis at every physical step. A positive gap proves these boxes remained disjoint in this parallel bracing trajectory. It does not cover crossing arm targets or broad sideways sweeps. Actual native environment contact was present on 2,916 of the 4,140 warmup-plus-measured steps across the three two-grip repetitions.

The initial acquisition gap peaked at 259.8 mm, inside the existing 300 mm acquisition envelope. The finite latch closes that gap during warmup. A preliminary harness incorrectly compared this permitted initial acquisition gap with the post-settling 150 mm criterion; the corrected report records both quantities and applies the settling criterion to the measured phase. No runtime limit was changed.

## Interpretation limits

These runs used **AMD EPYC 7763 64-Core Processor**, hosted Linux, with 9 visible/affinitized logical processors. The project retained its pinned two-thread native Rapier setting. Host scheduling and concurrent work are visible in per-repetition distributions and maximum durations. No owner hardware, Windows timing or rendering cost is inferred from this headless experiment.

The native library does not expose optional profiling monitors in this authenticated release. The benchmark therefore times supported native call boundaries directly. This separates solver/pipeline expense from the previously reported controller-only microseconds without substituting a model or analytical estimate.

The machine-readable summary includes the engine binary hash, verified native archive hashes, and Linux native-library hashes from the source-matched staging receipt. Raw traces retain every timing sample and one-second mechanical state observations. The adjacent figure compares the complete native call with the combined measured pipeline.

Reproduce from an authenticated source-matched stage:

```sh
Godot --headless --path STAGE --fixed-fps 60 -s res://tests/astromecha/arms/performance_test.gd -- --report=REPORT.json
```
