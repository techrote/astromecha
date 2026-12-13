"""Retain native contact-phase and actuator-work correction evidence."""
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


def retain(path: Path, destination: Path, name: str, scope: str) -> tuple[dict, dict]:
    raw = path.read_bytes()
    report = json.loads(raw)
    compressed = gzip.compress(raw, mtime=0)
    (destination / name).write_bytes(compressed)
    return report, {"file": name, "scope": scope, "source": report.get("source", {}),
                    "sha256": hashlib.sha256(compressed).hexdigest(),
                    "raw_sha256": hashlib.sha256(raw).hexdigest(),
                    "checks": report["checks"], "failures": report["failures"],
                    "failed_checks": report["failed_checks"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contact_report", type=Path)
    parser.add_argument("wrench_report", type=Path)
    parser.add_argument("delayed_work_report", type=Path)
    parser.add_argument("mixed_phase_report", type=Path)
    parser.add_argument("stage_receipt", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    contact, contact_file = retain(args.contact_report, args.destination, "native-articulation-contact-final.json.gz", "CLEAN_SOURCE_NATIVE_CONTACT_AND_ARTICULATION")
    wrench, wrench_file = retain(args.wrench_report, args.destination, "native-actuator-work-final.json.gz", "CLEAN_SOURCE_IMMEDIATE_NATIVE_TORQUE_TRANSACTION")
    delayed, delayed_file = retain(args.delayed_work_report, args.destination, "adverse-delayed-actuator-work.json.gz", "DEVELOPMENT_REAL_DEFERRED_WORK_COUNTER_FAILURE")
    mixed, mixed_file = retain(args.mixed_phase_report, args.destination, "adverse-mixed-phase-harness.json.gz", "DEVELOPMENT_HARNESS_PHASE_ERROR_PLUS_DEFERRED_WORK_FAILURE")
    receipt = json.loads(args.stage_receipt.read_text())
    for key in ("commit", "tree", "content_sha256"):
        if contact["source"][key] != wrench["source"][key] or contact["source"][key] != receipt["source"][key]:
            raise ValueError("Final native reports and staged source must agree")
    rows = []
    for case in contact["cases"]:
        if case["case"] != "compliant_landing":
            continue
        force = case["final"]["first_force_bearing_contact_receipt"]
        rows.append({"initial_hull_speed_m_s": case["initial_speed_m_s"],
                     "first_native_antecedent_normal_closing_m_s": case["first_contact_previous_tick_normal_approach_m_s"],
                     "first_force_antecedent_normal_closing_m_s": case["first_force_bearing_previous_tick_normal_approach_m_s"],
                     "first_force_post_solver_normal_closing_m_s": max(row["post_solver_normal_closing_speed_m_s"] for row in force["contacts"]),
                     "first_force_observed_physics_tick": force["observation_physics_tick"],
                     "first_force_impulse_epsilon_ns": force["impulse_epsilon_ns"],
                     "hull_contact_frames": case["hull_contact_frames"]})
    rotation = next(case for case in contact["cases"] if case["case"] == "rotating_contact_velocity")
    rotation_closing = max(row["previous_tick_estimate"]["normal_closing_speed_m_s"] for row in rotation["first_contact_rows"])
    free_angular_residual = next(case["max_angular_momentum_error_kg_m2_s"] for case in contact["cases"] if case["case"] == "free_articulation")
    summary = {"schema": 1, "mission": "ARTICULATED-CONTACT-AND-GRAPPLE-LOCOMOTION-001",
               "source": contact["source"], "engine": contact["engine"], "backend": contact["backend"], "rapier": contact["rapier"],
               "engine_binary_sha256": receipt["engine_sha256"],
               "native_linux_files": [row for row in receipt["runtime_files"] if row["path"].endswith(".so")],
               "source_integrity": receipt["source_integrity"],
               "articulation_checks": contact["checks"], "articulation_failures": contact["failures"],
               "actuator_checks": wrench["checks"], "actuator_failures": wrench["failures"],
               "contact_phases": rows, "rotating_contact_witness": rotation,
               "actuator_transactions": wrench["cases"],
               "max_corrected_actuator_work_error_j": max(row["work_error_j"] for row in wrench["cases"]),
               "max_corrected_angular_pair_residual_kg_m2_s": max(row["angular_pair_residual_kg_m2_s"] for row in wrench["cases"]),
               "evidence_files": [contact_file, wrench_file, delayed_file, mixed_file],
               "limitations": ["One-step antecedent material-point estimate is not exact time of impact.",
                               "Post-solver contact velocity is not approach speed.",
                               "Predictive manifold rows can have zero impulse and positive surface separation.",
                               "Immediate torque transaction evidence excludes later native joint/contact work.",
                               "General native angular momentum/contact limitations and owner acceptance remain separate."]}
    (args.destination / "contact-work-evidence-register.json").write_text(json.dumps(summary, indent=2) + "\n")
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0), constrained_layout=True)
    x = np.arange(len(rows))
    axes[0].bar(x-.18, [row["first_force_antecedent_normal_closing_m_s"] for row in rows], .35, label="One-step antecedent point motion", color="#26698c")
    axes[0].bar(x+.18, [row["first_force_post_solver_normal_closing_m_s"] for row in rows], .35, label="Native post-solver point motion", color="#c58b28")
    axes[0].set(xticks=x, xticklabels=[str(row["initial_hull_speed_m_s"]) for row in rows], xlabel="Initial flat-fixture hull speed (m/s)", ylabel="Normal closing speed (m/s)", title="First positive-impulse contact")
    axes[0].legend(fontsize=8)
    axes[1].semilogy(range(3), [row["work_error_j"] for row in delayed["cases"]], "s-", color="#aa4343", label="Deferred work counter")
    axes[1].semilogy(range(3), [row["work_error_j"] for row in wrench["cases"]], "o-", color="#26698c", label="Immediate native pair accounting")
    axes[1].set(xticks=range(3), xticklabels=["World X", "World Y", "World Z"], ylabel="Absolute work versus native ΔKE error (J)", title="Torque-work correction, same physical law")
    axes[1].legend(fontsize=8)
    for axis in axes:
        axis.grid(axis="y", alpha=.22)
    fig.suptitle("Contact phase and actuator work — authenticated Rapier3D 0.36.1", fontsize=14)
    fig.savefig(args.destination / "contact-phase-and-work.png", dpi=160)
    plt.close(fig)
    lines = ["# Native contact-phase and actuator-work evidence", "",
             f'Clean source `{contact["source"]["commit"]}`, tree `{contact["source"]["tree"]}`: **{contact["checks"]-contact["failures"]}/{contact["checks"]} articulation checks** and **{wrench["checks"]-wrench["failures"]}/{wrench["checks"]} immediate native torque checks** passed.', "",
             "## First contact survives downsampled observation", "",
             "Arm snapshots retain the first native manifold and the first contact with impulse magnitude above 0.000001 N·s for the arm generation. Each receipt preserves every qualifying point from that observed physics tick, its real native post-solver velocity, and the preceding material-point estimate. The estimate uses both bodies' native translation and rotation from exactly one fixed tick earlier; missing history or a changed material generation makes it unavailable. It is not an exact time-of-impact reconstruction.", "",
             "| Initial hull speed | First native antecedent | First force-bearing antecedent | First force-bearing post-solver |", "|---:|---:|---:|---:|"]
    for row in rows:
        lines.append("| " + " | ".join(f'{row[key]:.6f} m/s' for key in ("initial_hull_speed_m_s", "first_native_antecedent_normal_closing_m_s", "first_force_antecedent_normal_closing_m_s", "first_force_post_solver_normal_closing_m_s")) + " |")
    lines += ["", "All entries are the maximum normal closing speed among the relevant first-tick contact rows. A low post-solver value cannot establish a gentle approach: the solve has already changed the velocity. Native manifolds may begin with zero-impulse predictive points, which are not evidence of momentum absorption. Both first receipts are retained so those phases remain distinguishable.", "",
              f'The world-rotated, spinning target witness measured **{rotation["target_point_rotation_speed_m_s"]:.6f} m/s** target contact-point motion and **{rotation["maximum_target_point_velocity_error_m_s"]:.9f} m/s** error against its known angular-velocity cross radius. Its initial hull speed was 0.25 m/s, while the material-point relative normal approach was {rotation_closing:.6f} m/s. This confirms that target rotation is included and hull speed is not used as a substitute.', "",
              "The earlier landing disposition is unchanged: only the 0.25 m/s unassisted face fixture avoided eventual hull contact. The 0.5, 1 and 2 m/s cases remain retained adverse landing results.", "",
              "## Immediate native actuator work", "",
              "The pinned wrapper applies `torque × last fixed timestep` as an immediate native impulse. The old deferred counter did not close that transaction until a later callback, allowing subsequent joint/contact effects into its work estimate. The same torque witness first retained this failure, then replayed with only work accounting corrected. The force law, torque caps and physical integration remained unchanged.", "",
              "| Torque axis | Native kinetic-energy change | Corrected measured work | Absolute error |", "|---|---:|---:|---:|"]
    for axis, row in zip(("X", "Y", "Z"), wrench["cases"]):
        lines.append(f'| {axis} | {row["native_kinetic_change_j"]:.9f} J | {row["reported_work_j"]:.9f} J | {row["work_error_j"]:.9f} J |')
    lines += ["", f'Maximum internal angular-pair residual was **{summary["max_corrected_angular_pair_residual_kg_m2_s"]:.9f} kg·m²/s**; all three pure-torque linear residuals were zero. Native `body_get_kinetic_energy` supplies the independent energy observation. This isolates actuator delivery; later contact and ideal joint solving may dissipate or redistribute energy and are outside this transaction.', "",
              "A preliminary harness also mixed the latest native velocity with the preceding scene-node rotation during a process-frame observation, creating false angular residuals of 0.087–0.324 kg·m²/s. Measuring the transaction at the synchronized physics-frame boundary removed those six failed impulse/momentum assertions before the work correction. Both that harness trace and the subsequent three work-counter failures are retained with explicit development identities.", "",
              f'The complete assembly snapshot now reads pose and velocity through the native body-state interface and derives COM/inertia from that same snapshot. The retained free-articulation angular residual remains approximately {free_angular_residual:.3f} kg·m²/s; this observation correction does not erase broader native contact limitations or qualify owner gameplay acceptance.', "",
              "See `contact-work-evidence-register.json` for exact source, engine/native hashes, artifact hashes, full metrics and scope. The compressed reports retain all original samples, first contact receipts and adverse assertions.", ""]
    (args.destination / "native-contact-and-work.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
