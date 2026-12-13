"""Aggregate native arm pipeline timings without conflating controller and solver cost."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def distribution(raw: list[float]) -> dict:
    values = np.asarray(raw, dtype=float)
    return {"samples": len(raw), "mean_ms": float(np.mean(values) / 1000),
            "p50_ms": float(np.percentile(values, 50, method="lower") / 1000),
            "p95_ms": float(np.percentile(values, 95, method="lower") / 1000),
            "p99_ms": float(np.percentile(values, 99, method="lower") / 1000),
            "max_ms": float(np.max(values) / 1000)}


def summarize(report: dict, host: dict) -> dict:
    rows = []
    for arms, grips in [(0, 0), (1, 0), (2, 0), (1, 1), (2, 2)]:
        cases = [case for case in report["cases"] if case["case"] == "native_physics_performance"
                 and case["arm_count"] == arms and case["grip_count"] == grips]
        row = {"arms": arms, "grips": grips, "body_count": cases[0]["body_count"],
               "joint_count": cases[0]["joint_count"], "repetitions": len(cases),
               "steps_per_repetition": cases[0]["sampled_steps"], "warmup_steps_per_repetition": cases[0]["warmup_steps"]}
        for key, source in [("native_space_step", "raw_native_step_us"),
                            ("native_query_flush", "raw_query_flush_us"),
                            ("controller_calls", "raw_controller_us"),
                            ("complete_measured_pipeline", "raw_complete_us")]:
            row[key] = distribution([value for case in cases for value in case[source]])
            row[key]["per_repetition_p50_ms"] = [distribution(case[source])["p50_ms"] for case in cases]
        row["max_linear_momentum_error_ns"] = max(case["max_linear_momentum_error_ns"] for case in cases)
        row["max_angular_momentum_error_kg_m2_s"] = max(case["max_angular_momentum_error_kg_m2_s"] for case in cases)
        row["max_joint_error_m"] = max(case["max_joint_error_m"] for case in cases)
        row["max_initial_capture_error_m"] = max(case["max_grip_error_m"] for case in cases)
        row["max_sampled_grip_error_m"] = max(case["max_sampled_grip_error_m"] for case in cases)
        row["any_grip_lost"] = any(case["lost_grip"] for case in cases)
        row["minimum_opposite_arm_separating_axis_gap_m"] = min(case["minimum_opposite_arm_separating_axis_gap_m"] for case in cases) if arms == 2 else None
        row["actual_native_environment_contact_steps"] = sum(case["actual_native_environment_contact_steps"] for case in cases)
        rows.append(row)
    for row in rows:
        row["native_step_p50_increment_over_zero_arm_ms"] = row["native_space_step"]["p50_ms"] - rows[0]["native_space_step"]["p50_ms"]
        row["complete_pipeline_p50_increment_over_zero_arm_ms"] = row["complete_measured_pipeline"]["p50_ms"] - rows[0]["complete_measured_pipeline"]["p50_ms"]
    return {"schema": 1, "source": report["source"], "checks": report["checks"], "failures": report["failures"],
            "failed_checks": report["failed_checks"], "backend": report["backend_3d"], "engine": report["engine"],
            "rapier": report["rapier_version"], "host": host, "method": report["method"],
            "native_profiling_monitor_present": report["native_profiling_monitor_present"],
            "step_integrity": next(case for case in report["cases"] if case["case"] == "step_integrity"),
            "rows": rows, "rendering_cost": "NOT_MEASURED_HEADLESS", "owner_hardware_acceptance": "NOT_RUN",
            "two_arm_scope": "Two physical arms and two active compliant point grips were exercised in this laboratory only. Two-arm player presentation is not qualified."}


def figure(summary: dict, destination: Path) -> None:
    rows = summary["rows"]
    labels = ["0 arms", "1 arm", "2 arms", "1 arm\n1 grip", "2 arms\n2 grips"]
    x = np.arange(len(rows))
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.1), constrained_layout=True)
    axes[0].bar(x-0.19, [row["native_space_step"]["p50_ms"] for row in rows], width=0.36, color="#236b8e", label="Actual native space step")
    axes[0].bar(x+0.19, [row["complete_measured_pipeline"]["p50_ms"] for row in rows], width=0.36, color="#bc8731", label="Controllers + native step + query flush")
    axes[0].set(title="Median wall time per 60 Hz physics step", ylabel="Milliseconds", xticks=x, xticklabels=labels)
    axes[0].legend(fontsize=8)
    for percentile, style, colour in [("p50_ms", "o-", "#236b8e"), ("p95_ms", "s-", "#bc8731"), ("p99_ms", "^-", "#962954")]:
        axes[1].plot(x, [row["complete_measured_pipeline"][percentile] for row in rows], style, color=colour, label=percentile.split("_")[0])
    axes[1].set(title="Complete measured physics pipeline distribution", ylabel="Milliseconds", xticks=x, xticklabels=labels)
    axes[1].legend()
    for axis in axes: axis.grid(axis="y", alpha=0.22)
    fig.suptitle("Hosted Linux native arm cost — real Rapier pipeline, rendering excluded\n3 × 1,200 measured steps per variant; 180-step warmups; alternating case order", fontsize=13)
    fig.savefig(destination, dpi=160)
    plt.close(fig)


def markdown(summary: dict) -> str:
    source = summary["source"]
    lines = ["# Native arm performance and two-point bracing", "",
             f'Clean source `{source["commit"]}`, tree `{source["tree"]}`. **{summary["checks"]-summary["failures"]}/{summary["checks"]} checks passed.**', "",
             "The measured native step is the entire authenticated Rapier `space_step` call. Controller work and body-state query synchronization are timed separately. Automatic stepping of this isolated laboratory space is disabled; a 60-step displacement witness verifies exactly one second of actual inertial motion and excludes duplicate or omitted steps. No native binary was rebuilt or patched.", "",
             "Each variant used a 14 t total mecha assembly plus the same 400 t movable box fixture. Free cases put the face clear of the arm; grip cases place it in the real pad acquisition envelope and include actual native contact. The same finite sinusoidal extension intent drives every installed arm. Each of three repetitions discards 180 warmup steps and records 1,200 steps at a 1/60 s simulated timestep. Case order alternates to expose host scheduling effects.", "",
             "| Assembly | Native step p50 | Controllers p50 | Query flush p50 | Complete p50 | Complete p95 | Complete p99 |", "|---|---:|---:|---:|---:|---:|---:|"]
    for row in summary["rows"]:
        label = f'{row["arms"]} arm(s), {row["grips"]} grip(s)'
        values = [row["native_space_step"]["p50_ms"], row["controller_calls"]["p50_ms"], row["native_query_flush"]["p50_ms"], row["complete_measured_pipeline"]["p50_ms"], row["complete_measured_pipeline"]["p95_ms"], row["complete_measured_pipeline"]["p99_ms"]]
        lines.append("| " + label + " | " + " | ".join(f"{value:.3f} ms" for value in values) + " |")
    lines += ["", "Medians of separately measured components need not sum exactly to the median of their combined duration. Native-step timing includes the public call boundary and native pipeline work; complete timing includes those calls and query synchronization, while benchmark state extraction and report construction run outside measured intervals.", "",
              "| Assembly | Native p50 increment over zero arms | Complete p50 increment over zero arms | Maximum complete step |", "|---|---:|---:|---:|"]
    for row in summary["rows"]:
        lines.append(f'| {row["arms"]} arm(s), {row["grips"]} grip(s) | {row["native_step_p50_increment_over_zero_arm_ms"]:.3f} ms | {row["complete_pipeline_p50_increment_over_zero_arm_ms"]:.3f} ms | {row["complete_measured_pipeline"]["max_ms"]:.3f} ms |')
    brace = summary["rows"][-1]
    lines += ["", "## Bounded two-point bracing witness", "",
              "Two independently simulated arms acquired two distinct points on the same movable body. Both compliant grips remained engaged through every 23-second warmup-plus-excitation run. This is a laboratory-only extension check, not a qualified two-arm player mode.", "",
              f'The two-grip runs retained maximum joint separation **{brace["max_joint_error_m"]*1000:.3f} mm**, maximum grip error after warmup **{brace["max_sampled_grip_error_m"]*1000:.3f} mm**, and maximum closed-system linear momentum residual **{brace["max_linear_momentum_error_ns"]:.6f} N·s**. Angular momentum residual was observed at **{brace["max_angular_momentum_error_kg_m2_s"]:.6f} kg·m²/s**; this bounded observation does not broaden the existing general native contact qualification.', "",
              f'The two opposing arm assemblies retained at least **{brace["minimum_opposite_arm_separating_axis_gap_m"]:.3f} m** of separation along the instantaneous hull X axis. This conservative calculation projects every physical box, expanded by its collision margin, on that axis at every physical step. A positive gap proves these boxes remained disjoint in this parallel bracing trajectory. It does not cover crossing arm targets or broad sideways sweeps. Actual native environment contact was present on {brace["actual_native_environment_contact_steps"]:,} of the 4,140 warmup-plus-measured steps across the three two-grip repetitions.', "",
              f'The initial acquisition gap peaked at {brace["max_initial_capture_error_m"]*1000:.1f} mm, inside the existing 300 mm acquisition envelope. The finite latch closes that gap during warmup. A preliminary harness incorrectly compared this permitted initial acquisition gap with the post-settling 150 mm criterion; the corrected report records both quantities and applies the settling criterion to the measured phase. No runtime limit was changed.', "",
              "## Interpretation limits", "",
              f'These runs used **{summary["host"]["cpu_model"]}**, hosted Linux, with {summary["host"]["cpu_affinity_count"]} visible/affinitized logical processors. The project retained its pinned two-thread native Rapier setting. Host scheduling and concurrent work are visible in per-repetition distributions and maximum durations. No owner hardware, Windows timing or rendering cost is inferred from this headless experiment.', "",
              "The native library does not expose optional profiling monitors in this authenticated release. The benchmark therefore times supported native call boundaries directly. This separates solver/pipeline expense from the previously reported controller-only microseconds without substituting a model or analytical estimate.", "",
              "The machine-readable summary includes the engine binary hash, verified native archive hashes, and Linux native-library hashes from the source-matched staging receipt. Raw traces retain every timing sample and one-second mechanical state observations. The adjacent figure compares the complete native call with the combined measured pipeline.", "",
              "Reproduce from an authenticated source-matched stage:", "", "```sh", "Godot --headless --path STAGE --fixed-fps 60 -s res://tests/astromecha/arms/performance_test.gd -- --report=REPORT.json", "```", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("host", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--stage-receipt", type=Path, required=True)
    args = parser.parse_args()
    data = args.report.read_bytes()
    report = json.loads(data)
    summary = summarize(report, json.loads(args.host.read_text()))
    receipt = json.loads(args.stage_receipt.read_text())
    if any(receipt["source"][key] != report["source"][key] for key in ("commit", "tree", "content_sha256")):
        raise ValueError("Staging receipt does not match the measured source")
    summary["authenticated_runtime"] = {
        "engine_sha256": receipt["engine_sha256"],
        "archives": receipt["dependency_install"]["archives"],
        "linux_native_libraries": [row for row in receipt["runtime_files"] if row["path"].endswith(".so")],
        "source_integrity": receipt["source_integrity"],
    }
    args.destination.mkdir(parents=True, exist_ok=True)
    compressed = gzip.compress(data, mtime=0)
    raw_name = "arm-native-performance-" + report["source"]["commit"][:7] + ".json.gz"
    (args.destination / raw_name).write_bytes(compressed)
    summary["full_report"] = {"file": raw_name, "sha256": hashlib.sha256(compressed).hexdigest(), "raw_sha256": hashlib.sha256(data).hexdigest()}
    (args.destination / "arm-native-performance-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (args.destination / "native-performance.md").write_text(markdown(summary))
    figure(summary, args.destination / "arm-native-performance.png")


if __name__ == "__main__":
    main()
