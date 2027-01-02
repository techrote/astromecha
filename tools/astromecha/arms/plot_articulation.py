"""Plot the actual arm_articulation_test trajectories, including adverse landings."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def load(path: Path) -> dict:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def norm(value) -> float:
    return float(np.linalg.norm(value))


def plot(report: dict, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.facecolor": "white"})
    colours = ["#236b8e", "#b78a12", "#d45c36", "#962954"]
    landings = [case for case in report["cases"] if case["case"] == "compliant_landing"]
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.6), constrained_layout=True)
    for index, case in enumerate(landings):
        samples = case["samples"]
        t = [row["t_s"] for row in samples]
        colour = colours[index % len(colours)]
        label = f'{case["initial_speed_m_s"]:g} m/s; hull contact {case.get("hull_contact_frames", "?")} ticks'
        hull = [row["assembly"]["bodies"][0] for row in samples]
        axes[0, 0].plot(t, [-row["linear_velocity_m_s"][2] for row in hull], color=colour, label=label)
        axes[0, 1].plot(t, [row["arm"]["reach_m"] for row in samples], color=colour)
        axes[0, 2].plot(t, [norm(row["angular_velocity_rad_s"]) for row in hull], color=colour)
        contact_force = [sum(norm(contact["impulse_ns"]) for contact in row["arm"]["contacts"]) * 60 / 1000 for row in samples]
        axes[1, 0].plot(t, contact_force, color=colour)
        expected = np.array([0.0, 0.0, -14000 * case["initial_speed_m_s"]])
        axes[1, 1].plot(t, [norm(np.asarray(row["closed_momentum_ns"]) - expected) for row in samples], color=colour)
        axes[1, 2].plot(t, [row["arm"]["actuator_heat_j"] / 1000 for row in samples], color=colour)
        axes[1, 2].plot(t, [row["arm"]["actuator_work_j"] / 1000 for row in samples], color=colour, linestyle="--", alpha=0.8)
    axes[0, 0].axhline(0, color="#444", linewidth=0.7)
    settings = [("Forward hull speed", "m/s (+ toward face)"), ("Actual shoulder-to-pad reach", "m"),
                ("Hull angular disturbance", "rad/s"), ("Sampled contact impulse / step", "kN; 10 Hz plotted samples"),
                ("Closed-system linear momentum residual", "N s"), ("Actuator work and absorption", "kJ; solid absorbed, dashed supplied")]
    for axis, (title, ylabel) in zip(axes.flat, settings):
        axis.set(title=title, xlabel="Time (s)", ylabel=ylabel)
        axis.grid(alpha=0.2)
    axes[0, 0].legend(fontsize=8, loc="best")
    fig.suptitle("Compliant arm contact with a movable 400 t face\n0.25 m/s avoided hull contact; higher-speed runs are adverse landing evidence", fontsize=14)
    fig.savefig(destination / "arm-contact-characterisation.png", dpi=150)
    plt.close(fig)

    case = next(row for row in report["cases"] if row["case"] == "free_articulation")
    samples = case["samples"]
    t = [row["t_s"] for row in samples]
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.6), constrained_layout=True)
    axes[0, 0].plot(t, [norm(row["assembly"]["linear_momentum_ns"]) for row in samples], color="#236b8e")
    axes[0, 1].plot(t, [norm(row["assembly"]["angular_momentum_world_kg_m2_s"]) for row in samples], color="#962954")
    first_com = np.asarray(samples[0]["assembly"]["center_of_mass_world_m"])
    axes[0, 2].plot(t, [norm(np.asarray(row["assembly"]["center_of_mass_world_m"]) - first_com) * 1e6 for row in samples], color="#377f45")
    axes[1, 0].plot(t, [row["arm"]["actuator_work_j"] for row in samples], label="Supplied", color="#236b8e")
    axes[1, 0].plot(t, [row["arm"]["actuator_heat_j"] for row in samples], label="Absorbed", color="#d45c36")
    axes[1, 0].plot(t, [row["assembly"]["kinetic_energy_j"] for row in samples], label="Kinetic", color="#377f45")
    axes[1, 0].legend()
    axes[1, 1].plot(t, [row["arm"]["constraint_error_m"] * 1000 for row in samples], color="#236b8e")
    for stop in [row for row in report["cases"] if row["case"] == "mechanical_stop"]:
        axes[1, 2].plot([row["t_s"] for row in stop["samples"]], [row["elbow_angle_rad"] for row in stop["samples"]], label=f'{stop["torque_sign"]:+g} × 10 kNm')
    axes[1, 2].axhline(1.35, color="#444", linestyle="--", linewidth=0.8)
    axes[1, 2].axhline(-1.35, color="#444", linestyle="--", linewidth=0.8)
    axes[1, 2].legend(fontsize=8)
    settings = [("Free-assembly linear momentum residual", "N s"), ("Free-assembly angular momentum residual", "kg m²/s"),
                ("Assembly COM drift", "µm"), ("Motor work, absorption and kinetic energy", "J"),
                ("Maximum physical pivot separation", "mm"), ("Motors-off elbow hard-stop witness", "radians from initial joint frame")]
    for axis, (title, ylabel) in zip(axes.flat, settings):
        axis.set(title=title, xlabel="Time (s)", ylabel=ylabel)
        axis.grid(alpha=0.2)
    fig.suptitle("Actual Rapier articulation, momentum and mechanical-stop witnesses\nFinite internal torque actuation; no commanded body poses or velocities", fontsize=14)
    fig.savefig(destination / "arm-momentum-and-limits.png", dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    plot(load(args.report), args.destination)


if __name__ == "__main__":
    main()
