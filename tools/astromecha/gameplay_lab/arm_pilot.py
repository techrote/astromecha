"""Record the articulated arm loop using only ordinary browser input.

The pilot may read exported observations to decide when to brake, grip or release.
It cannot call game methods or assign game state. Laboratory course resets go
through visible console buttons, or the documented Backslash key.
"""
from __future__ import annotations

import argparse
from functools import partial
from http.server import ThreadingHTTPServer
import json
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

from pilot import Pilot, OBSERVE, capture_observation
from qualify import Handler, verify_site, ready, observe, write_json


def vector_distance(a, b):
    return math.sqrt(sum((float(x) - float(y)) ** 2 for x, y in zip(a, b)))


def rotate_vector(q, vector):
    x, y, z, w = map(float, q)
    tx = 2 * (y * vector[2] - z * vector[1])
    ty = 2 * (z * vector[0] - x * vector[2])
    tz = 2 * (x * vector[1] - y * vector[0])
    return [vector[0] + w * tx + y * tz - z * ty,
            vector[1] + w * ty + z * tx - x * tz,
            vector[2] + w * tz + x * ty - y * tx]


def qualify_first_contact(result):
    """Retain the earliest native contact, including unsafe pilot arrivals.

    A low speed observed after a collision is not proof of a gentle arrival.
    The preceding exported physics sample bounds the approach independently of
    the eventual successful grip. Native contact-point velocity remains a
    distinct measurement; no hull-speed substitution is made for that field.
    """
    generation = result.get("course_initial_state", {}).get("spawn_generation")
    previous = None
    for batch in result.get("instrumented_batches", []):
        for sample in batch.get("payload", {}).get("samples", []):
            if sample.get("generation") != generation:
                continue
            arms = sample.get("mechanics", {}).get("arms", [])
            contact = next((row.get("arm", {}) for row in arms
                            if row.get("arm", {}).get("contact_count", 0) > 0), None)
            if contact is None:
                previous = sample
                continue
            current_speed = vector_distance(sample.get("velocity", [0, 0, 0]), [0, 0, 0])
            preceding_speed = vector_distance((previous or sample).get("velocity", [0, 0, 0]), [0, 0, 0])
            measurement = {"physics_tick": sample.get("tick"),
                "previous_physics_tick": (previous or {}).get("tick"),
                "hull_speed_at_first_report_m_s": current_speed,
                "hull_speed_before_first_report_m_s": preceding_speed,
                "contacts": contact.get("contacts", []),
                "interpretation": "Hull approach speed is separate from each native contact-point relative velocity. The preceding sample is one exported step earlier, not a solver-internal pre-impact callback."}
            result["first_contact_measurement"] = measurement
            passed = max(current_speed, preceding_speed) <= .25
            result.setdefault("checks", []).append({
                "case": "earliest physical contact follows braking to at most 0.25 m/s hull speed",
                "pass": passed, "measured": measurement})
            if not passed:
                result["status"] = "FAIL"
                result.setdefault("error", "Unsafe ordinary-input arrival exceeded the exploratory 0.25 m/s hull-speed envelope")
            return


class ArmPilot(Pilot):
    def arm(self):
        state = self.state()
        collection = state.get("arms") or {}
        rows = collection.get("arms") or []
        selected = collection.get("selected_index", 0)
        return next((row for row in rows if row.get("index") == selected), {})

    def check(self, label, passed, measured=None):
        self.result.setdefault("checks", []).append({
            "case": label, "pass": bool(passed), "measured": measured,
            "clock": self.clock(), "tick": self.state()["physics_tick"],
        })
        if not passed:
            raise AssertionError(label + ": " + repr(measured))

    def tick_until(self, predicate, *, seconds=45, step=6):
        """Feedback uses the public read-only observation, never a game call."""
        start = self.state()["physics_tick"]
        while self.state()["physics_tick"] - start < int(seconds * 60):
            current = self.state()
            if predicate(current, self.arm()):
                return current
            self.ticks(step)
        raise TimeoutError("arm observation predicate not reached within simulation budget")

    def enter_course(self, scenario):
        course = "landing" if scenario in ("contact", "swing", "recoil") else scenario
        if course == "transit":
            # The visible course selector must expose any additional initial
            # condition; do not invoke a hidden reset API from JavaScript.
            self.setting("arm_lab_transit", True)
        elif course == "landing":
            before = self.state()["spawn_generation"]
            self.action("press", "Backslash")
            self.wait("astromechaState.spawn_generation > " + str(before) + " && astromechaState.arms && astromechaState.arms.count > 0", 45)
            self.rearm()
        else:
            self.setting("arm_lab_" + course, True)
        self.ticks(30)
        self.check("explicit course reset created a physical arm", self.state().get("arms", {}).get("count", 0) > 0)
        self.check("course starts in manual flight", self.state().get("mode") == "manual", self.state().get("mode"))
        self.result["course_initial_state"] = self.state()
        self.checkpoint("01-course-initial")

    def select_reach(self):
        state = self.state()
        course = state.get("arm_course") or {}
        surface = course.get("surface_world_m")
        if not isinstance(surface, list) or len(surface) != 3:
            raise RuntimeError("course must export its authored surface_world_m for read-only pilot aiming")
        if not state.get("arms", {}).get("operation_mode"):
            self.action("press", "KeyU")
            self.wait("astromechaState.arms.operation_mode", 15)
        self.aim_world(surface)
        self.action("press", "KeyI")
        self.ticks(120)
        self.result["reach_request_state"] = self.state()
        self.check("reach intent was admitted", self.state().get("arms", {}).get("request_sequence", 0) > 0)
        self.checkpoint("02-reaching")

    def approach(self, transit=False):
        # Start with an actual main-engine burn, then actual retrograde RCS.
        # Candidate 44086ac exposed a real pilot error: waiting for full spool
        # and taking a screenshot before braking produced 1.6--3.1 m/s contact.
        # Close courses now use an ordinary short key pulse. The immediate key
        # release/cut/brake sequence contains no telemetry or screenshot delay.
        if transit:
            self.action("down", "KeyW")
            try:
                self.wait("astromechaState.speed >= 3.0", 60)
            finally:
                self.page.keyboard.up("KeyW")
                self.keys.discard("KeyW")
                self.page.keyboard.press("KeyX")
            self.checkpoint("03-main-burn-complete")
            # Deliberately conservative reverse authority plus 5 m covers
            # observation and engine spool delay. This is a pilot decision,
            # not an automatic game flight controller.
            self.tick_until(lambda state, row: self.pad_gap(row) <=
                float(state["speed"]) ** 2 / (2 * .75) + 5.0, seconds=40)
            self.action("down", "KeyB")
        else:
            row = {"action": "bounded_main_pulse_then_brake", "requested_wall_ms": 250,
                "start": self.clock(), "tick": self.state()["physics_tick"],
                "authority": "ordinary browser W down/up, X press, B down; actual events retained"}
            self.result["actions"].append(row)
            self.keys.add("KeyW")
            try:
                self.page.keyboard.down("KeyW")
                self.page.wait_for_timeout(250)
            finally:
                self.page.keyboard.up("KeyW")
                self.keys.discard("KeyW")
                self.page.keyboard.press("KeyX")
                self.page.keyboard.down("KeyB")
                self.keys.add("KeyB")
                row["end"] = self.clock()
            self.checkpoint("03-main-burn-complete")
        try:
            self.wait("astromechaState.speed <= .16 && astromechaState.brake", 90)
        finally:
            self.action("up", "KeyB")
        self.checkpoint("04-retrograde-braked")

        start = self.state()["physics_tick"]
        first_contact = None
        # Finite manoeuvring pulses retain approach through the actual engine
        # while allowing the arm's physical contact to absorb the remainder.
        while self.state()["physics_tick"] - start < 60 * 90:
            state, row = self.state(), self.arm()
            arm, grip = row.get("arm", {}), row.get("grip", {})
            candidate = grip.get("candidate", {})
            actual_contact = int(arm.get("contact_count", 0)) > 0 or float(arm.get("peak_contact_force_n", 0)) > 0
            if actual_contact and first_contact is None:
                first_contact = {"state": state, "clock": self.clock()}
                self.result["first_physical_contact"] = first_contact
            close = float(candidate.get("distance_m", 999.0)) <= 0.06
            bounded_fragment_acquisition = self.result.get("scenario") == "fragment" and close
            if candidate.get("available") and (actual_contact or bounded_fragment_acquisition):
                break
            if state["speed"] < 0.12 and not actual_contact:
                self.short_trim_pulse()
            elif state["speed"] > 0.25 and not actual_contact:
                self.hold("KeyB", 6)
            else:
                self.ticks(6)
        else:
            raise TimeoutError("ordinary approach did not establish a bounded valid pad contact")
        self.checkpoint("05-contact-before-grip")
        self.result["contact_before_grip"] = self.state()
        self.result["actual_arm_contact_before_grip"] = first_contact is not None
        if self.result.get("scenario") != "fragment":
            self.check("actual physical arm contact before acquisition", first_contact is not None)
        self.action("press", "KeyO")
        self.wait("astromechaState.arms.arms[0].grip.active", 20)
        self.checkpoint("06-grip-engaged")
        self.check("main thrust disengaged while gripping", self.state().get("main_throttle", 1) == 0)

    def short_trim_pulse(self):
        row = {"action": "bounded_trim_pulse", "key": "KeyZ", "requested_wall_ms": 70,
               "start": self.clock(), "tick": self.state()["physics_tick"]}
        self.result["actions"].append(row)
        self.keys.add("KeyZ")
        try:
            self.page.keyboard.down("KeyZ")
            self.page.wait_for_timeout(70)
        finally:
            self.page.keyboard.up("KeyZ")
            self.keys.discard("KeyZ")
            row["end"] = self.clock()

    def pad_gap(self, row):
        pad = row.get("arm", {}).get("pad_world_m")
        surface = (self.state().get("arm_course") or {}).get("surface_world_m")
        if not pad or not surface:
            return math.inf
        # The initial landing/transit course has a world+Z exposed face.
        return float(pad[2]) - float(surface[2])

    def hold_anchor(self):
        before = self.state()
        self.ticks(240)
        row = self.arm()
        self.check("sustained physical grip with propulsion off", row.get("grip", {}).get("active", False), row.get("grip"))
        self.check("main propulsion remained off", self.state().get("main_throttle", 1) == 0)
        self.result["anchored_hold"] = {"before": before, "after": self.state()}
        self.checkpoint("07-anchored-hold")

    def inspect_arm_view(self):
        # The first rear-view recording hid the links behind the hull. Orbit
        # the existing independent camera with ordinary RMB strokes only.
        before = self.state()
        self.execute([["orbit", 155, -35, 3, 8]])
        self.ticks(60)
        self.result["oblique_visual_inspection"] = {"before": before, "after": self.state(),
            "reason": "Expose physical port links, pad and material surface during pull/push/release"}
        self.check("ordinary camera orbit retained physical grip", self.arm().get("grip", {}).get("active", False))
        self.checkpoint("07b-oblique-arm-view")

    def pull_push_release(self):
        before = self.state()
        self.hold("BracketLeft", 120)
        self.checkpoint("08-pulled")
        after = self.state()
        self.check("pull retained physical attachment", self.arm().get("grip", {}).get("active", False))
        self.result["pull_observation"] = {"before": before, "after": after,
            "hull_displacement_m": vector_distance(before["position"], after["position"])}
        # A fixed button duration is not proof of push-off: retained inward
        # momentum can still dominate. Observe actual relative outward motion.
        push_start = self.state()["physics_tick"]
        self.action("down", "BracketRight")
        try:
            self.tick_until(lambda state, row: state["physics_tick"] - push_start >= 30 and
                (not row.get("grip", {}).get("active", False) or self.outward_speed(state) >= .06), seconds=8)
        finally:
            self.action("up", "BracketRight")
        self.checkpoint("09-pushed")
        self.check("push retained physical attachment until deliberate release", self.arm().get("grip", {}).get("active", False))
        self.check("physical push established outward relative momentum", self.outward_speed(self.state()) >= .06, self.outward_speed(self.state()))
        before_release = self.state()
        self.action("press", "KeyO")
        self.wait("!astromechaState.arms.arms[0].grip.active", 15)
        at_release = self.state()
        self.ticks(180)
        self.checkpoint("10-inertial-release")
        after_release = self.state()
        self.check("release remained released", not self.arm().get("grip", {}).get("active", True))
        self.check("release used no main thrust", after_release.get("main_throttle", 1) == 0)
        self.result["release_observation"] = {"before": before_release, "at_observation": at_release,
            "after": after_release, "post_release_hull_displacement_m": vector_distance(at_release["position"], after_release["position"]),
            "limitation": "Low-frequency browser snapshots do not resolve an instantaneous velocity jump. Use the native/high-rate release ledger for that predicate."}

    def outward_speed(self, state):
        course = state.get("arm_course") or {}
        normal = course.get("normal_world", [0, 0, 1])
        target = course.get("target_velocity_m_s", [0, 0, 0])
        velocity = state.get("velocity", [0, 0, 0])
        return sum((float(velocity[i]) - float(target[i])) * float(normal[i]) for i in range(3))

    def swing_release(self):
        before = self.state()
        self.hold("KeyA", 90)
        self.ticks(120)
        self.checkpoint("08-one-anchor-swing")
        held = self.arm().get("grip", {}).get("active", False)
        self.result["swing_observation"] = {"before": before, "after": self.state(), "grip_retained": held,
            "external_input": "ordinary finite KeyA translation thrust for 90 requested physics ticks"}
        self.check("one-anchor lateral manoeuvre retained grip", held)
        self.action("press", "KeyO")
        self.ticks(180)
        self.checkpoint("09-swing-release")
        self.check("swing release is disengaged", not self.arm().get("grip", {}).get("active", True))

    def anchored_recoil(self):
        # Recoil candidate 44086ac retained the port contact reticle. The actual
        # starboard tool correctly refused to fire outside its 35 degree arc.
        # Re-aim by ordinary mouse at observed hull-relative material patches;
        # accept only the actual muzzle ray hitting the contacted body.
        trials = []
        for offset_x in (3.15, 2.0, 1.0, 0.0, -1.0):
            sample = self.latest_sample()
            offset = rotate_vector(sample["hull_quaternion"], [offset_x, -1.35, -20.0])
            point = [sample["position"][i] + offset[i] for i in range(3)]
            self.aim_world(point)
            observed = self.latest_sample()
            target_id = (self.state().get("arm_course") or {}).get("target_body_id")
            valid = not observed.get("aim_limited", True) and observed.get("physical_hit_id") == target_id
            trials.append({"requested_world_m": point, "physics_tick": observed.get("tick"),
                "aim_limited": observed.get("aim_limited"), "muzzle_hit_id": observed.get("physical_hit_id"),
                "target_body_id": target_id, "valid": valid})
            if valid:
                break
        self.result["recoil_aim_trials"] = trials
        self.check("ordinary re-aim found material within the unchanged tool arc", trials[-1]["valid"], trials)
        self.check("physical grip remains engaged before recoil", self.arm().get("grip", {}).get("active", False))
        before = self.state()
        self.fire(60)
        self.ticks(90)
        self.checkpoint("08-anchored-excavation")
        after = self.state()
        self.check("ordinary weapon fired while anchored", after["shots"] > before["shots"], {"before": before["shots"], "after": after["shots"]})
        self.result["recoil_observation"] = {"before": before, "after": after,
            "grip_retained": self.arm().get("grip", {}).get("active", False),
            "interpretation": "A support-cell hit may legitimately retire the grip; inspect the physical event and material ledger."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--export-run", default="local-source-matched")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--scenario", choices=["contact", "transit", "moving", "fragment", "swing", "recoil"], default="contact")
    parser.add_argument("--browser", choices=["chromium", "firefox"], default="chromium")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--render-profile", default="laboratory-batched", choices=["standard", "laboratory", "laboratory-batched"])
    parser.add_argument("--render-scale", default="0.25", choices=["1", "0.75", "0.5", "0.375", "0.25"])
    parser.add_argument("--max-wall", type=int, default=900)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    args.video.mkdir(parents=True, exist_ok=True)
    result = {"schema": 1, "mission": "ARTICULATED-CONTACT-AND-GRAPPLE-LOCOMOTION-001",
        "source_requested": args.source, "export_run": args.export_run, "scenario": args.scenario,
        "binding_profile": "candidate", "status": "FAIL", "checks": [], "actions": [], "checkpoints": [],
        "console": [], "page_errors": [], "request_failures": [], "responses": [], "cleanup_errors": [],
        "authority": "ordinary keyboard/mouse input; read-only exported observations",
        "environment": {"platform": platform.platform(), "cpu_count": os.cpu_count(),
            "headless": args.headless, "render_profile": args.render_profile, "render_scale": args.render_scale,
            "laboratory_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()}}
    server = None
    try:
        manifest = verify_site(args.site)
        result["source"] = manifest["source"]
        if manifest["source"]["commit"] != args.source:
            raise RuntimeError("wrong application commit")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(args.site)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        query = urlencode({"lab": "1", "lab_sync": "1", "render": args.render_profile,
            "scale": args.render_scale, "measure": "1", "telemetry": "high"})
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
            result["environment"]["browser"] = args.browser
            result["environment"]["browser_version"] = browser.version
            context = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1,
                record_video_dir=str(args.video), record_video_size={"width": 1280, "height": 720})
            page = context.new_page()
            video = page.video
            observe(page, result)
            pilot = ArmPilot(page, result, args.output, time.monotonic() + args.max_wall + 240)
            try:
                result["cold_start_ms"] = ready(page, url)
                if page.evaluate("astromechaBuild.commit") != args.source or pilot.state()["rapier"] != "0.36.1":
                    raise RuntimeError("runtime source/backend identity mismatch")
                page.evaluate(OBSERVE)
                pilot.rearm()
                result["initial_state"] = pilot.state()
                result["clock_start"] = pilot.clock()
                pilot.deadline = time.monotonic() + args.max_wall
                pilot.enter_course(args.scenario)
                pilot.select_reach()
                pilot.approach(transit=args.scenario == "transit")
                pilot.hold_anchor()
                if args.render_profile == "standard":
                    pilot.inspect_arm_view()
                if args.scenario == "swing":
                    pilot.swing_release()
                elif args.scenario == "recoil":
                    pilot.anchored_recoil()
                else:
                    pilot.pull_push_release()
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
                    qualify_first_contact(result)
                except Exception as error:
                    result["observation_error"] = repr(error)
                    if result["status"] == "SCRIPT_COMPLETE":
                        result["status"] = "SCRIPT_COMPLETE_WITH_OBSERVATION_ERROR"
                result["script_errors"] = [row for row in result["console"] if "SCRIPT ERROR" in row.get("text", "") or "Parse Error" in row.get("text", "")]
                if result["script_errors"] or result["page_errors"]:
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
    print(json.dumps({"status": result["status"], "scenario": args.scenario, "error": result.get("error")}), flush=True)
    return 0 if result["status"] == "SCRIPT_COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
