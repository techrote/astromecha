"""Plot measured articulated-contact experiments without upgrading their claims.

Native standalone grip, native arm, and browser gameplay are reported separately.
For browser momentum, external impulse integrals are subtracted only where the
integrated observer publishes them; every body in the closed-system snapshot is
included. Powered/damped mechanisms are not subjected to energy conservation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity(path):
    return {"file": path.name, "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def norm(v):
    return math.sqrt(sum(float(x) ** 2 for x in v))


def sub(a, b):
    return [float(x) - float(y) for x, y in zip(a, b)]


def scalar_stats(values):
    finite = sorted(float(v) for v in values if isinstance(v, (int, float)) and math.isfinite(v))
    if not finite:
        return {"count": 0}
    def percentile(fraction):
        index = (len(finite) - 1) * fraction
        low = math.floor(index)
        high = math.ceil(index)
        return finite[low] + (finite[high] - finite[low]) * (index - low)
    return {"count": len(finite), "mean": statistics.fmean(finite), "p50": percentile(.50),
            "p95": percentile(.95), "p99": percentile(.99), "max": finite[-1]}


def style_axes(axes):
    for ax in axes.flat:
        ax.grid(True, alpha=.22)
        ax.spines[["top", "right"]].set_visible(False)


def native_contact(path, output):
    data = read(path)
    landings = [case for case in data.get("cases", []) if case.get("case") == "compliant_landing"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    summary = {"identity": identity(path), "status": data.get("status"), "backend": data.get("backend"),
               "scope": "native arm + dynamic target exploratory contact; no player/owner acceptance", "cases": []}
    for case in landings:
        samples = case.get("samples", [])
        label = str(case["initial_speed_m_s"]) + " m/s approach"
        t = [row["t_s"] for row in samples]
        hull_speed = [norm(row["assembly"]["bodies"][0]["linear_velocity_m_s"]) for row in samples]
        force = [sum(float(contact.get("step_mean_force_n", 0)) for contact in row["arm"].get("contacts", [])) / 1000 for row in samples]
        reach = [row["arm"]["reach_m"] for row in samples]
        p0 = samples[0]["closed_momentum_ns"] if samples else [0, 0, 0]
        momentum_error = [norm(sub(row["closed_momentum_ns"], p0)) for row in samples]
        axes[0, 0].plot(t, hull_speed, label=label)
        axes[0, 1].plot(t, force, label=label)
        axes[1, 0].plot(t, reach, label=label)
        axes[1, 1].plot(t, momentum_error, label=label)
        summary["cases"].append({k: v for k, v in case.items() if k not in ("samples", "final")})
        summary["cases"][-1]["native_peak_contact_force_n"] = case.get("final", {}).get("peak_contact_force_n")
    axes[0, 0].set(ylabel="Hull speed (m/s)", xlabel="Simulation time (s)", title="Residual velocity changes through real contact")
    axes[0, 1].set(ylabel="Sampled contact impulse / tick (kN)", xlabel="Simulation time (s)", title="Reported mean force, sampled at retained cadence")
    axes[1, 0].set(ylabel="Shoulder-to-pad distance (m)", xlabel="Simulation time (s)", title="Physical reach / compression")
    axes[1, 1].set(ylabel="Closed-system |ΔP| (N·s)", xlabel="Simulation time (s)", title="Linear momentum measurement error")
    axes[0, 0].legend(fontsize=8)
    style_axes(axes)
    fig.suptitle("ASTROMECHA arm contact — native exploratory operating envelope", fontsize=14)
    fig.savefig(output / "native-contact.png", dpi=170)
    plt.close(fig)
    return summary


def native_grip(path, output):
    data = read(path)
    samples = data.get("samples", [])
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    groups = sorted({row["case"] for row in samples})
    current_force_available = all("delivered_force_n" in row for row in samples)
    for key in groups:
        rows = [row for row in samples if row["case"] == key]
        t = [row["time_s"] for row in rows]
        axes[0, 0].plot(t, [row["delivered_force_n"] if current_force_available else row["force_n"] for row in rows], label=key)
        axes[0, 1].plot(t, [row["constraint_error_m"] * 1000 for row in rows], label=key)
        axes[1, 0].plot(t, [row["linear_error_ns"] for row in rows], label=key)
        axes[1, 1].plot(t, [row["angular_error_nms"] for row in rows], label=key)
    axes[0, 0].set(ylabel="Delivered grip force (N)" if current_force_available else "Running maximum delivered grip force (N)",
                   xlabel="Simulation time (s)", title="Finite compliant grip force" if current_force_available else "Running peak force — historical sample semantics")
    axes[0, 1].set(ylabel="Anchor error (mm)", xlabel="Simulation time (s)", title="Error after power-limited latch engagement")
    axes[1, 0].set(ylabel="|ΔP − external J| (N·s)", xlabel="Simulation time (s)", title="Measured linear impulse ledger residual")
    axes[1, 1].set(ylabel="|ΔL − external angular J| (N·m·s)", xlabel="Simulation time (s)", title="Measured angular impulse ledger residual")
    axes[0, 0].legend(fontsize=8)
    style_axes(axes)
    fig.suptitle("ASTROMECHA standalone grip — actual dynamic body mass ratios", fontsize=14)
    fig.savefig(output / "native-grip-momentum.png", dpi=170)
    plt.close(fig)
    return {"identity": identity(path), "passed": data.get("passed"), "backend": data.get("backend"),
            "scope": data.get("evidence_kind"), "metrics": data.get("metrics"), "failed_assertions": data.get("failed_assertions")}


def native_combined(path, output):
    """Plot an actual arm, hull and free target as one measured closed system."""
    data = read(path)
    report = {"identity": identity(path), "passed": data.get("passed"), "checks": data.get("checks"),
        "backend": data.get("backend_3d"), "scope": data.get("scope"), "cases": []}
    for case in data.get("cases", []):
        rows = case.get("samples", [])
        if not rows:
            continue
        times = [row["t_s"] for row in rows]
        first = rows[0]
        p0, l0 = first["closed"]["linear"], first["closed"]["angular"]
        j0, k0 = first["applied_external_impulse_ns"], first["applied_external_angular_impulse_nms"]
        p_error = [norm(sub(sub(row["closed"]["linear"], p0), sub(row["applied_external_impulse_ns"], j0))) for row in rows]
        l_error = [norm(sub(sub(row["closed"]["angular"], l0), sub(row["applied_external_angular_impulse_nms"], k0))) for row in rows]
        force = [norm(row["grip"].get("last_wrench", {}).get("delivered_force_n", [0, 0, 0])) / 1000 for row in rows]
        assembly_p0 = first["closed"]["assembly"]["linear_momentum_ns"]
        target_p0 = first["closed"]["target"]["linear_momentum_ns"]
        fig, axes = plt.subplots(3, 2, figsize=(13, 11), constrained_layout=True)
        axes[0, 0].plot(times, [row["arm"]["reach_m"] for row in rows], label="Physical shoulder-to-pad reach")
        axes[0, 0].plot(times, [row["arm"]["target_reach_m"] for row in rows], linestyle="--", label="Finite actuator reference")
        contact_rows = [row for row in rows if row["arm"].get("contact_count", 0)]
        axes[0, 0].scatter([row["t_s"] for row in contact_rows], [row["arm"]["reach_m"] for row in contact_rows],
                           color="#a73425", s=8, label="Native link/environment contact")
        axes[0, 0].set(ylabel="m", title="Pull, push, release and actuated clearance")
        axes[0, 0].legend(fontsize=7)
        axes[0, 1].plot(times, force, color="#c77b28", label="Actual delivered point force")
        axes[0, 1].fill_between(times, 0, force, where=[row["grip"].get("active", False) for row in rows], color="#c77b28", alpha=.15)
        axes[0, 1].set(ylabel="kN", title="Finite compliant attachment load")
        axes[1, 0].plot(times, [row["closed"]["assembly"]["linear_momentum_ns"][2] - assembly_p0[2] for row in rows], label="Mech assembly ΔPz")
        axes[1, 0].plot(times, [row["closed"]["target"]["linear_momentum_ns"][2] - target_p0[2] for row in rows], label="Target ΔPz")
        axes[1, 0].plot(times, [row["applied_external_impulse_ns"][2] - j0[2] for row in rows], linestyle="--", color="#777777", label="External Jz")
        axes[1, 0].set(ylabel="N·s", title="Measured opposed reaction along the approach axis")
        axes[1, 0].legend(fontsize=8)
        axes[1, 1].plot(times, p_error, color="#3c917d")
        axes[1, 1].set(ylabel="N·s", title="Closed-system |ΔP − external J|")
        axes[2, 0].plot(times, l_error, color="#9c5c80")
        axes[2, 0].set(ylabel="N·m·s", title="Angular ledger residual — retained native solver limitation")
        axes[2, 1].plot(times, [row["closed"]["kinetic_j"] for row in rows], label="System kinetic energy")
        axes[2, 1].plot(times, [row["closed"]["assembly"]["kinetic_energy_j"] for row in rows], label="Mech assembly kinetic energy")
        axes[2, 1].plot(times, [row["closed"]["target"]["kinetic_energy_j"] for row in rows], label="Target kinetic energy")
        axes[2, 1].set(ylabel="J", title="Powered and damped system; energy is not conserved")
        axes[2, 1].legend(fontsize=8)
        # Phase boundaries are authored experiment actions, not inferred events.
        phase_rows = [rows[0]] + [row for before, row in zip(rows, rows[1:]) if row["phase"] != before["phase"]]
        for ax in axes.flat:
            ax.set_xlabel("Simulation time (s)")
            for phase in phase_rows[1:]:
                ax.axvline(phase["t_s"], color="#777777", alpha=.25, linewidth=.7)
        style_axes(axes)
        fig.suptitle("ASTROMECHA native coupled machinery — " + case["case"] +
                     " / target " + str(case["actual_target_mass_kg"] / 1000) + " t", fontsize=14)
        filename = "native-coupled-" + case["case"] + ".png"
        fig.savefig(output / filename, dpi=170)
        plt.close(fig)
        summary = {key: value for key, value in case.items() if key not in ("samples", "final_arm", "final_grip")}
        summary.update(plot=filename, retained_samples=len(rows),
            retained_sample_maximum_linear_residual_ns=max(p_error),
            retained_sample_maximum_angular_residual_nms=max(l_error),
            phase_boundaries=[{"t_s": row["t_s"], "phase": row["phase"]} for row in phase_rows],
            energy_scope="Native kinetic energies only. Actuator and grip work are omitted so historical and corrected work traces are never conflated; no energy-conservation predicate is imposed on powered or damped operations.")
        report["cases"].append(summary)
    return report


def browser(path, output, native=False):
    data = read(path)
    retained = {}
    batches = [{"payload": {"samples": data.get("samples", [])}}] if native else data.get("instrumented_batches") or []
    for batch in batches:
        for original in batch.get("payload", {}).get("samples", []):
            row = original.copy()
            if row.get("mechanics", {}).get("arms"):
                if native:
                    row["generation"] = row["mechanics"]["arms"][0]["arm"].get("generation", 0)
                retained[(row.get("generation", 0), row["tick"])] = row
    rows = [retained[key] for key in sorted(retained)]
    if not rows:
        return {"identity": identity(path), "status": data.get("status"), "error": "No retained high-rate arm mechanics samples", "claims": []}
    # Each explicit reset defines a new system. Never compare P across resets.
    generations = {row.get("generation", 0) for row in rows}
    generation = max(generations, key=lambda value: sum(row.get("generation", 0) == value for row in rows)) if native else rows[-1].get("generation", 0)
    rows = [row for row in rows if row.get("generation", 0) == generation]
    origin_tick = rows[0]["tick"]
    t = [(row["tick"] - origin_tick) / 60.0 for row in rows]
    mechanics = [row["mechanics"] for row in rows]
    arms = [row["arms"][0]["arm"] for row in mechanics]
    grips = [row["arms"][0]["grip"] for row in mechanics]
    systems = [row["closed_system"] for row in mechanics]
    p0 = systems[0]["linear_momentum_ns"]
    l0 = systems[0]["angular_momentum_world_nms"]
    j0 = mechanics[0].get("external_linear_impulse_ns", [0, 0, 0])
    k0 = mechanics[0].get("external_angular_impulse_world_nms", [0, 0, 0])
    p_error, l_error, hull_speed = [], [], []
    for system, mech in zip(systems, mechanics):
        p_error.append(norm(sub(sub(system["linear_momentum_ns"], p0), sub(mech.get("external_linear_impulse_ns", [0, 0, 0]), j0))))
        l_error.append(norm(sub(sub(system["angular_momentum_world_nms"], l0), sub(mech.get("external_angular_impulse_world_nms", [0, 0, 0]), k0))))
        hull = next((body for body in system["bodies"] if body.get("name") == "PlayerMecha"), None)
        hull_speed.append(norm(hull["linear_velocity_m_s"]) if hull else math.nan)
    fig, axes = plt.subplots(3, 2, figsize=(13, 11), constrained_layout=True)
    axes[0, 0].plot(t, hull_speed, color="#236c8a", label="Hull speed")
    axes[0, 0].set(ylabel="m/s", title="Approach, braking and contact")
    axes[0, 1].plot(t, [a.get("reach_m", math.nan) for a in arms], label="Actual reach")
    axes[0, 1].plot(t, [a.get("target_reach_m", math.nan) for a in arms], linestyle="--", label="Actuator reference")
    axes[0, 1].set(ylabel="m", title="Reference and actual machinery")
    axes[0, 1].legend(fontsize=8)
    axes[1, 0].plot(t, [g.get("load_ratio", 0) for g in grips], label="Grip load / rated limit", color="#c77b28")
    axes[1, 0].axhline(1, color="#a73425", linestyle="--", label="Rated load")
    axes[1, 0].fill_between(t, 0, [1 if g.get("active") else 0 for g in grips], color="#4b9e8c", alpha=.15, label="Grip active")
    axes[1, 0].set(ylabel="Ratio", title="Finite physical grip and release")
    axes[1, 0].legend(fontsize=8)
    axes[1, 1].plot(t, p_error, color="#3c917d")
    axes[1, 1].set(ylabel="N·s", title="Closed-system linear ledger residual")
    axes[2, 0].plot(t, l_error, color="#9c5c80")
    axes[2, 0].set(ylabel="N·m·s", title="Observed angular ledger residual — no blanket acceptance")
    axes[2, 1].plot(t, [s["kinetic_energy_j"] for s in systems], label="System kinetic energy")
    axes[2, 1].fill_between(t, 0, [s["kinetic_energy_j"] if g.get("active") else 0 for s, g in zip(systems, grips)],
                            color="#4b9e8c", alpha=.15, label="Physical grip engaged")
    axes[2, 1].set(ylabel="J", title="Powered, dissipative system; not an energy-conservation test")
    axes[2, 1].legend(fontsize=8)
    for ax in axes.flat:
        ax.set_xlabel("Simulation time within selected generation (s)")
    style_axes(axes)
    fig.suptitle(("ASTROMECHA native ordinary-input integration — " if native else "ASTROMECHA recorded browser gameplay — ") + str(data.get("scenario", data.get("suite", "unknown"))), fontsize=14)
    fig.savefig(output / ("native-application-contact-momentum.png" if native else "browser-contact-momentum.png"), dpi=170)
    plt.close(fig)
    events = {}
    for grip in grips:
        event = grip.get("last_event") or {}
        if event:
            events[(event.get("serial"), event.get("physics_tick"))] = event
    active_rows = [row for row, grip in zip(rows, grips) if grip.get("active")]
    elapsed_s = (rows[-1].get("engine_us", 0) - rows[0].get("engine_us", 0)) / 1e6
    return {"identity": identity(path), "source": data.get("source"), "scenario": data.get("scenario"),
        "status": data.get("status"), "checks": data.get("checks"), "generation": generation,
        "retained_physics_samples": len(rows), "sample_start_tick": rows[0]["tick"], "sample_end_tick": rows[-1]["tick"],
        "active_grip_sample_count": len(active_rows), "actual_contact_samples": sum(a.get("contact_count", 0) > 0 for a in arms),
        "maximum_linear_ledger_residual_ns": max(p_error), "maximum_angular_ledger_residual_nms": max(l_error),
        "maximum_grip_load_ratio": max(g.get("load_ratio", 0) for g in grips),
        "maximum_grip_error_m": max(g.get("constraint_error_m", 0) for g in grips),
        "maximum_arm_error_m": max(a.get("constraint_error_m", 0) for a in arms),
        "first_contact_measurement": data.get("first_contact_measurement"),
        "first_force_bearing_contact_measurement": data.get("first_force_bearing_contact_measurement"),
        "free_coast_measurement": data.get("free_coast_measurement"),
        "observed_physics_hz_over_wall_span": (rows[-1]["tick"] - rows[0]["tick"]) / elapsed_s if elapsed_s > 0 else None,
        "render_fps_monitor_physics_sampled": scalar_stats([row.get("render_fps_monitor") for row in rows]),
        "physics_process_monitor_ms": scalar_stats([1000 * row["physics_process_monitor_s"] for row in rows if "physics_process_monitor_s" in row]),
        "arm_controller_cost_us": scalar_stats([a.get("last_cost_us") for a in arms]),
        "grip_running_mean_cost_us": scalar_stats([g.get("mean_step_cost_us") for g in grips]),
        "grip_events": list(events.values()), "body_ids_at_start": [b.get("id") for b in systems[0]["bodies"]],
        "ledger_scope": "Closed-system bodies and published external impulse integrals; native backend angular limitations remain independently reportable.",
        "evidence_scope": data.get("evidence") if native else "Recorded actual browser ordinary input",
        "performance_scope": "Observed CI software-renderer wall span and engine monitors. Render monitor values are physics-sampled, not independent frames; Web clock costs are quantized. No owner hardware or zero/one/two-arm comparative cost claim."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--articulation", type=Path)
    parser.add_argument("--grip", type=Path)
    parser.add_argument("--browser", type=Path)
    parser.add_argument("--application", type=Path, help="Native integrated ordinary-input application report")
    parser.add_argument("--combined", type=Path, help="Native coupled arm/hull/target pull-push-release report")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"schema": 1, "owner_acceptance": "NOT_RUN", "disposition": "DRAFT_HOLD"}
    if args.articulation:
        report["native_articulation"] = native_contact(args.articulation, args.output)
    if args.grip:
        report["native_grip"] = native_grip(args.grip, args.output)
    if args.browser:
        report["browser"] = browser(args.browser, args.output)
    if args.application:
        report["native_application"] = browser(args.application, args.output, native=True)
    if args.combined:
        report["native_combined"] = native_combined(args.combined, args.output)
    (args.output / "evidence-summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "sections": list(report)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
