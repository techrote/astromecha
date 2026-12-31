"""Execute source-matched native flight, fracture, presentation and application tests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from runtime import run_logged, write_json

SUITES = [
    ("flight", "res://tests/astromecha/flight_test.gd", "ASTROMECHA_FLIGHT_RESULT "),
    ("flight-collision", "res://tests/astromecha/flight_collision_test.gd", "ASTROMECHA_FLIGHT_COLLISION_RESULT "),
    ("asteroid", "res://tests/astromecha/asteroid_test.gd", "ASTROMECHA_ASTEROID_RESULT "),
    ("asteroid-mounted", "res://tests/astromecha/asteroid_mounted_test.gd", "ASTROMECHA_ASTEROID_MOUNTED_RESULT "),
    ("asteroid-stress", "res://tests/astromecha/asteroid_stress_test.gd", "ASTROMECHA_ASTEROID_STRESS_RESULT "),
    ("presentation", "res://tests/astromecha/presentation_test.gd", "ASTROMECHA_PRESENTATION_RESULT "),
    ("camera-control-002", "res://tests/astromecha/control_camera_002_test.gd", "ASTROMECHA_CAMERA002_RESULT "),
    ("camera-lock-transition-002", "res://tests/astromecha/camera_lock_transition_test.gd", "ASTROMECHA_LOCK_TRANSITION_RESULT "),
    ("camera-reset-path-002", "res://tests/astromecha/camera_reset_path_test.gd", "ASTROMECHA_CAMERA_RESET_PATH_RESULT "),
    ("camera-obstruction-recovery-002", "res://tests/astromecha/camera_obstruction_recovery_test.gd", "ASTROMECHA_CAMERA_OBSTRUCTION_RECOVERY_RESULT "),
    ("camera-owned-assembly", "res://tests/astromecha/camera_owned_assembly_test.gd", "ASTROMECHA_CAMERA_OWNED_ASSEMBLY_RESULT "),
    ("camera-attitude-acquisition-002", "res://tests/astromecha/camera_attitude_acquisition_test.gd", "ASTROMECHA_CAMERA_ATTITUDE_ACQUISITION_RESULT "),
    ("recoil-comparison", "res://tests/astromecha/presentation_recoil_comparison.gd", "ASTROMECHA_RECOIL_RESULT "),
    ("application", "res://tests/astromecha/application_route.gd", "ASTROMECHA_APPLICATION_RESULT "),
    ("render-profile", "res://tests/astromecha/render_profile_test.gd", "ASTROMECHA_RENDER_PROFILE_RESULT "),
    ("esdf-propulsion", "res://tests/astromecha/esdf_propulsion_test.gd", "ASTROMECHA_ESDF_RESULT "),
    ("esdf-startup", "res://tests/astromecha/esdf_startup_test.gd", "ASTROMECHA_ESDF_STARTUP_RESULT "),
    ("esdf-articulation", "res://tests/astromecha/esdf_articulation_test.gd", "ASTROMECHA_ESDF_ARTICULATION_RESULT "),
    ("arms-articulation", "res://tests/astromecha/arm_articulation_test.gd", "ARM_ARTICULATION_RESULT "),
    ("arms-actuator-wrench", "res://tests/astromecha/arms/actuator_wrench_test.gd", "ARM_ACTUATOR_WRENCH_RESULT "),
    ("arms-grip", "res://tests/astromecha/arms/grip_test.gd", "ASTROMECHA_GRIP_RESULT "),
    ("arms-grip-assembly", "res://tests/astromecha/arms/arm_grip_test.gd", "ASTROMECHA_ARM_GRIP_RESULT "),
    ("arms-performance", "res://tests/astromecha/arms/performance_test.gd", "ARM_PERFORMANCE_RESULT "),
    ("cinematic-flight-view", "res://tests/astromecha/cinematic_flight_view_test.gd", "ASTROMECHA_CINEMATIC_VIEW_RESULT "),
    ("esdf-side-boost", "res://tests/astromecha/side_boost_test.gd", "ASTROMECHA_SIDE_BOOST_JSON "),
    ("arms-contact-rack", "res://tests/astromecha/arms/contact_rack_test.gd", "ASTROMECHA_CONTACT_RACK_RESULT "),
    ("arms-contact-rack-native", "res://tests/astromecha/arms/contact_rack_native_test.gd", "ASTROMECHA_CONTACT_RACK_NATIVE_RESULT "),
    ("arms-reach-controller", "res://tests/astromecha/arms/arm_reach_controller_test.gd", "ASTROMECHA_ARM_REACH_CONTROLLER_RESULT "),
    ("arms-application", "res://tests/astromecha/arms/application_test.gd", "ASTROMECHA_ARM_APPLICATION_RESULT "),
    ("arms-recoil-lifecycle", "res://tests/astromecha/arms/recoil_test.gd", "ASTROMECHA_ARM_RECOIL_RESULT "),
    ("traversal-tether", "res://tests/astromecha/harpoon_traversal_test.gd", "HARPOON_GAME_SUMMARY "),
    ("traversal-panel", "res://tests/astromecha/harpoon_panel_test.gd", "HARPOON_PANEL_RESULT "),
    ("traversal-wrap", "res://tests/astromecha/harpoon_wrap_test.gd", "HARPOON_WRAP_RESULT "),
    ("fragment-timing", "res://tests/astromecha/fragment_timing_test.gd", "FRAGMENT_TIMING_RESULT "),
    ("held-toggle", "res://tests/astromecha/toggle_hold_test.gd", "HELD_TOGGLE_RESULT "),
    ("fragment-lead-guide", "res://tests/astromecha/fragment_lead_guide_test.gd", "FRAGMENT_LEAD_GUIDE_RESULT "),
]

MINIMUM_ARM_CHECKS = {
    "camera-owned-assembly": 11,
    "esdf-propulsion": 92,
    "esdf-startup": 14,
    "esdf-articulation": 35,
    "arms-articulation": 77,
    "arms-actuator-wrench": 20,
    "arms-grip": 285,
    "arms-grip-assembly": 50,
    "arms-performance": 146,
    "cinematic-flight-view": 17,
    "esdf-side-boost": 54,
    "arms-contact-rack": 18,
    "arms-contact-rack-native": 11,
    "arms-reach-controller": 10,
    "arms-application": 23,
    "arms-recoil-lifecycle": 66,
    "traversal-tether": 11,
    "traversal-panel": 18,
    "traversal-wrap": 9,
    "fragment-timing": 17,
    "held-toggle": 15,
    "fragment-lead-guide": 14,
}


def run(stage: Path, output: Path) -> dict:
    staged = json.loads((stage / "astromecha-stage.json").read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=True)
    report = {"source": staged["source"], "status": "PASS", "suites": [],
              "evidence": "headless_scripted_functional", "owner_control_feel": "NOT_RUN",
              "owner_hardware_performance": "NOT_RUN"}
    for name, script, marker in SUITES:
        log = output / (name + ".log")
        evidence_flags = ["--", "--report=" + str((output / (name + "-trace.json")).resolve())] if name.startswith("arms-") or name == "esdf-articulation" else []
        # Startup qualification must exercise the real unforced default, even
        # after persisted mode flags exist.  A preset override masks that path.
        preset_flags = [] if name == "esdf-startup" else ["--esdf-controls" if name.startswith(("esdf-", "traversal-", "fragment-", "held-")) else "--legacy-controls"]
        feature_flags = {"cinematic-flight-view": ["--cinematic-camera", "--flight-readout"], "esdf-side-boost": ["--side-boosts"]}.get(name, [])
        row = run_logged([staged["engine"], "--headless", "--path", str(stage),
                          "--fixed-fps", "60", "--script", script, "--",
                          *preset_flags, *feature_flags,
                          *evidence_flags[1:]], log,
                         timeout=900 if name == "application" else 300, abort_on_script_error=True)
        text = log.read_text(encoding="utf-8", errors="replace")
        found = [line.split(marker, 1)[1] for line in text.splitlines() if marker in line]
        result = json.loads(found[0]) if len(found) == 1 else None
        row.update(suite=name, result=result)
        traversal_receipt = name in {"traversal-tether", "traversal-panel", "traversal-wrap", "fragment-timing"}
        assertions = result.get("completed" if traversal_receipt else "checks", 0) if result else 0
        check_count = len(assertions) if isinstance(assertions, list) else int(assertions)
        failed_assertions = result.get("failed" if traversal_receipt else "failures", -1) if result else -1
        failure_count = len(failed_assertions) if isinstance(failed_assertions, list) else int(failed_assertions)
        backend = result.get("backend_3d", result.get("backend")) if result else None
        row["check_count"] = check_count
        row["failure_count"] = failure_count
        row["minimum_check_count"] = MINIMUM_ARM_CHECKS.get(name, 1)
        row["coverage_complete"] = check_count >= row["minimum_check_count"]
        row["pass"] = bool(row["returncode"] == 0 and not row["script_errors"] and result
                           and failure_count == 0
                           and (not traversal_receipt or (result.get("failures", []) == []
                                and result.get("passed") == result.get("completed")))
                           and row["coverage_complete"]
                           and backend == "RapierPhysicsServer3D")
        if not row["pass"]:
            report["status"] = "FAIL"
        report["suites"].append(row)
        write_json(output / "qualification.json", report)
        print(json.dumps({"suite": name, "pass": row["pass"], "elapsed_s": row["elapsed_s"],
                          "checks": check_count,
                          "failures": failure_count}), flush=True)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    return 0 if run(args.stage, args.output)["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
