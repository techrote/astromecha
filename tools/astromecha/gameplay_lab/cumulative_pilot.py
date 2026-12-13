"""Continuous ESDF flight, physical contact and excavation through ordinary input.

The only controls are the same browser keyboard, mouse and visible flight console
available to an owner. Exported state and high-rate observations are read-only.
One explicit initial course reset precedes the measured continuous session; no
further scene reset, game setter, transform write or velocity write is allowed.
"""
from __future__ import annotations

import argparse
from functools import partial
from http.server import ThreadingHTTPServer
import json
from importlib.metadata import version
import math
import os
from pathlib import Path
import platform
import subprocess
import threading
import time
import traceback
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

from arm_pilot import qualify_first_contact, qualify_free_coast, qualify_free_flight_approach, vector_distance
from esdf_arm_pilot import ESDFArmPilot, qualify_reacquisition
from pilot import OBSERVE, capture_observation
from qualify import Handler, verify_site, ready, observe, write_json


class CumulativePilot(ESDFArmPilot):
    def phase(self, name):
        current = self.state()
        self.result.setdefault("cumulative_phases", []).append({
            "name": name, "tick": current["physics_tick"], "generation": current["spawn_generation"],
            "clock": self.clock(), "state": current})

    def manual_contact_mode(self):
        # A real pilot mode selection avoids asking the arm's free-coast
        # conservation predicate to ignore legitimate Acro attitude impulses.
        for _ in range(4):
            if self.state().get("mode") == "manual":
                return
            self.action("press", "Tab")
            self.ticks(6)
        self.check("ordinary Tab can select Manual contact operation", False, self.state().get("mode"))

    def release_after_excavation(self):
        if self.arm().get("grip", {}).get("active", False):
            self.release_and_coast("18")
            return
        # Destruction of the actual supporting material may have already
        # retired the grip. Do not press O again and accidentally reacquire it.
        self.result["excavation_retired_grip"] = self.arm().get("grip", {})
        self.hold("BracketLeft", 120)
        clear_start = None
        clear_state = None
        start = self.state()["physics_tick"]
        while self.state()["physics_tick"] - start < 15 * 60:
            current = self.state()
            assembly = current.get("arm_assembly", {})
            clear = (assembly.get("native_contacts_observed") is True
                     and assembly.get("environment_contact_count") == 0
                     and assembly.get("active_grips") == 0)
            if not clear:
                clear_start, clear_state = None, None
            elif clear_start is None:
                clear_start, clear_state = current["physics_tick"], current
            elif current["physics_tick"] - clear_start >= 180:
                self.result["free_coast_observation"] = {
                    "start_tick": clear_start, "end_tick": current["physics_tick"],
                    "before": clear_state, "after": current,
                    "policy": "Support retirement followed by ordinary finite retraction and three-second separated coast"}
                self.checkpoint("18-contact-free-after-excavation")
                return
            self.ticks(6)
        raise TimeoutError("Excavation release did not establish three seconds of isolated coast")

    def run_combined(self):
        initial = self.state()
        self.check("unmodified launch defaults to ESDF Acro standby",
                   initial.get("propulsion_management", {}).get("preset") == "esdf"
                   and initial.get("mode") == "acro"
                   and not initial.get("propulsion_management", {}).get("engaged"),
                   initial.get("propulsion_management"))
        self.action("press", "KeyH")
        self.ticks(6)
        self.checkpoint("00a-cumulative-help")
        self.action("press", "KeyH")
        self.action("press", "KeyJ")
        self.ticks(6)
        self.checkpoint("00b-physical-diagnostics")
        self.action("press", "KeyJ")
        self.setting("camera_follow", "radial")
        self.enter_course("transit")
        self.result["continuous_generation"] = self.state()["spawn_generation"]
        self.result["continuous_start_tick"] = self.state()["physics_tick"]
        self.result["render_initial"] = self.state().get("render_lab", {})
        self.result["render_window_start"] = self.page.evaluate(
            "({ms:performance.now(),tick:astromechaState.physics_tick,engine_us:astromechaState.render_engine_us})")
        self.phase("ESDF travel, coast, physical retrograde braking and trim")
        self.approach(transit=True)
        self.phase("bounded physical contact and explicit grip")
        self.check("ESDF approach arrived with deliberate main-engine standby",
                   not self.state().get("propulsion_management", {}).get("engaged", True)
                   and self.state().get("main_throttle", 1) == 0)
        self.action("press", "ShiftLeft")
        self.ticks(12)
        interlock = self.state().get("propulsion_management", {})
        self.check("visible grip interlock refuses main engagement without cancelling mechanics",
                   not interlock.get("engaged", True)
                   and "GRIP ACTIVE" in interlock.get("inhibition", "")
                   and interlock.get("mechanically_constrained") is True
                   and interlock.get("assistance_policy") == "manual_finite_rcs_only_while_gripped"
                   and self.arm().get("grip", {}).get("active", False), interlock)
        self.checkpoint("06b-visible-grip-propulsion-inhibit")
        self.manual_contact_mode()
        self.hold_anchor()
        self.phase("unpowered mechanically constrained hold")
        self.inspect_arm_view()
        self.pull_push_release()
        self.result["first_free_coast_observation"] = self.result.get("free_coast_observation")
        self.phase("physical pull, push, release and isolated transit")
        self.reacquire_contact()
        self.check("same continuous course reacquired a physical grip",
                   self.arm().get("grip", {}).get("active", False))
        self.phase("valid physical contact reacquisition")
        self.manual_contact_mode()
        self.hold_anchor()
        before = self.state()
        self.anchored_recoil()
        after = self.state()
        self.check("anchored ordinary tool use detached actual material",
                   after.get("field", {}).get("detached_cells", 0) > before.get("field", {}).get("detached_cells", 0),
                   {"before": before.get("field"), "after": after.get("field")})
        self.phase("independent aiming and anchored material excavation")
        # Ordinary orbit remains available with physical equipment and recoil.
        self.execute([["orbit", -95, 45, 2, 8]])
        self.ticks(30)
        self.checkpoint("17-independent-camera-after-excavation")
        self.phase("independent spherical camera and elastic following")
        self.release_after_excavation()
        self.phase("released return to independent inertial flight")
        final = self.state()
        self.check("continuous cumulative session never reset its physical generation",
                   final["spawn_generation"] == self.result["continuous_generation"],
                   {"start": self.result["continuous_generation"], "end": final["spawn_generation"]})
        self.check("final independent flight retains physical assembly with propulsion off",
                   not self.arm().get("grip", {}).get("active", True)
                   and final.get("arm_assembly", {}).get("active_grips") == 0
                   and not final.get("propulsion_management", {}).get("engaged", True)
                   and final.get("main_throttle", 1) == 0,
                   final.get("arm_assembly"))
        self.result["continuous_end_tick"] = final["physics_tick"]
        self.result["render_window_end"] = self.page.evaluate(
            "({ms:performance.now(),tick:astromechaState.physics_tick,engine_us:astromechaState.render_engine_us})")
        self.result["continuous_duration_simulation_s"] = (
            self.result["continuous_end_tick"] - self.result["continuous_start_tick"]) / 60.0
        self.checkpoint("19-cumulative-complete")


def qualify_cumulative(result):
    """Retain subsystem gates and require an uninterrupted generation/recording."""
    qualify_free_flight_approach(result)
    qualify_first_contact(result)
    qualify_reacquisition(result)
    final_coast = result.get("free_coast_observation")
    for label, request in (("first transit coast", result.get("first_free_coast_observation")),
                           ("final free-flight coast", final_coast)):
        if request:
            result["free_coast_observation"] = request
            qualify_free_coast(result)
            result.setdefault("cumulative_coast_measurements", []).append({
                "phase": label, "measurement": result.get("free_coast_measurement")})
    result["free_coast_observation"] = final_coast
    generation = result.get("continuous_generation")
    phases = result.get("cumulative_phases", [])
    actual_no_legacy_brake = not any("KeyB" in row.get("args", []) or row.get("key") == "KeyB" for row in result.get("actions", []))
    checks = [
        ("continuous combined session records all eight physical phases", len(phases) == 8),
        ("every cumulative phase belongs to the same physical generation",
         bool(phases) and all(row.get("generation") == generation for row in phases)),
        ("ESDF combined session never invokes historical universal B braking", actual_no_legacy_brake),
        ("continuous gameplay captures synchronized high-rate physical evidence",
         bool(result.get("instrumented_batches")) and not result.get("observation_error")),
    ]
    for label, passed in checks:
        result.setdefault("checks", []).append({"case": label, "pass": bool(passed)})
    if not all(passed for _, passed in checks):
        result["status"] = "FAIL"
        result.setdefault("error", "Continuous cumulative qualification predicates were not satisfied")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--export-run", default="local-source-matched")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--browser", choices=["chromium", "firefox"], default="firefox")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--executable", type=Path, help="Explicit system browser; its actual version is retained")
    parser.add_argument("--render-profile", choices=["standard", "laboratory", "laboratory-batched"], default="laboratory-batched")
    parser.add_argument("--render-scale", choices=["1", "0.75", "0.5", "0.375", "0.25"], default="0.25")
    parser.add_argument("--max-wall", type=int, default=1500)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    args.video.mkdir(parents=True, exist_ok=True)
    result = {"schema": 1, "mission": "CUMULATIVE-FLIGHT-AND-ARTICULATION-INTEGRATION-001",
        "source_requested": args.source, "export_run": args.export_run, "scenario": "cumulative-combined",
        "binding_profile": "candidate", "control_preset": "esdf", "recording": "true",
        "status": "FAIL", "checks": [], "actions": [], "checkpoints": [],
        "console": [], "page_errors": [], "request_failures": [], "responses": [], "cleanup_errors": [],
        "authority": "ordinary keyboard/mouse/visible console input; read-only exported observations",
        "timing_scope": "continuous recorded gameplay; strict unpaused rendering is separately qualified",
        "render_requested": {"render": args.render_profile, "scale": args.render_scale, "measure": "1", "telemetry": "high"},
        "environment": {"platform": platform.platform(), "cpu_count": os.cpu_count(),
            "headless": args.headless, "playwright": version("playwright"), "render_profile": args.render_profile, "render_scale": args.render_scale,
            "laboratory_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "laboratory_tree": subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], text=True).strip()}}
    server = None
    try:
        manifest = verify_site(args.site)
        result["source"] = manifest["source"]
        if manifest["source"]["commit"] != args.source:
            raise RuntimeError("wrong application commit")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(args.site)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        # No controls override: this trial verifies the product's actual default.
        query = urlencode({"lab": "1", "lab_sync": "1", **result["render_requested"]})
        url = "http://127.0.0.1:" + str(server.server_port) + "/index.html?" + query
        with sync_playwright() as runtime:
            launch = {"headless": args.headless}
            if args.executable:
                launch["executable_path"] = str(args.executable)
            if args.browser == "chromium":
                launch["args"] = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"]
            else:
                launch["firefox_user_prefs"] = {"webgl.force-enabled": True}
            browser = getattr(runtime, args.browser).launch(**launch)
            result["environment"].update(browser=args.browser, browser_version=browser.version)
            context = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1,
                record_video_dir=str(args.video), record_video_size={"width": 1280, "height": 720})
            page = context.new_page()
            video = page.video
            observe(page, result)
            pilot = CumulativePilot(page, result, args.output, time.monotonic() + args.max_wall + 240)
            try:
                result["cold_start_ms"] = ready(page, url)
                current = pilot.state()
                if (page.evaluate("astromechaBuild.commit") != args.source or current.get("rapier") != "0.36.1"
                        or current.get("backend") != "RapierPhysicsServer3D" or not current.get("engine", "").startswith("4.7.2")):
                    raise RuntimeError("runtime source/backend identity mismatch")
                page.evaluate(OBSERVE)
                pilot.rearm()
                result["initial_state"] = pilot.state()
                result["clock_start"] = pilot.clock()
                pilot.deadline = time.monotonic() + args.max_wall
                pilot.run_combined()
                result["status"] = "SCRIPT_COMPLETE"
            except Exception as error:
                result.update(error=repr(error), traceback=traceback.format_exc())
                try:
                    pilot.checkpoint("failure")
                except Exception:
                    pass
            finally:
                pilot.deadline = max(pilot.deadline, time.monotonic() + 30)
                pilot.cleanup()
                try:
                    result["last_state"] = pilot.state()
                    result["final_workload_state"] = result["last_state"]
                    result["clock_end"] = pilot.clock()
                    if not result["last_state"].get("menu"):
                        pilot.action("press", "KeyM")
                        pilot.wait("astromechaState.menu && astromechaState.paused", 20)
                    capture_observation(page, result, args.output)
                    qualify_cumulative(result)
                except Exception as error:
                    result["observation_error"] = repr(error)
                    result["status"] = "FAIL"
                result["script_errors"] = [row for row in result["console"] if "SCRIPT ERROR" in row.get("text", "") or "Parse Error" in row.get("text", "")]
                if result["script_errors"] or result["page_errors"] or result["request_failures"]:
                    result["status"] = "FAIL"
                write_json(args.output / "run.json", result)
                try:
                    context.close()
                    if video:
                        video.save_as(str(args.video / "gameplay.webm"))
                        original = Path(video.path())
                        if original.exists() and original.name != "gameplay.webm":
                            original.unlink()
                except Exception as error:
                    result["video_error"] = repr(error)
                    result["status"] = "FAIL"
                browser.close()
        verify_site(args.site)
    except Exception as error:
        result.update(error=repr(error), traceback=traceback.format_exc(), status="FAIL")
    finally:
        if server:
            server.shutdown()
        write_json(args.output / "run.json", result)
    print(json.dumps({"status": result["status"], "scenario": result["scenario"], "error": result.get("error")}), flush=True)
    return 0 if result["status"] == "SCRIPT_COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
