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
    """Prefer persistent native receipts so export cadence cannot hide contact.

    The predictive manifold and force-bearing event are separate measurements.
    Native antecedents reconstruct material points one fixed tick before the
    observed event; neither those estimates nor hull samples are exact TOI.
    """
    generation = result.get("course_initial_state", {}).get("spawn_generation")
    retained = {}
    for batch in result.get("instrumented_batches", []):
        for sample in batch.get("payload", {}).get("samples", []):
            if sample.get("generation") == generation:
                retained[sample["tick"]] = sample
    rows = [retained[tick] for tick in sorted(retained)]
    receipt_keys = (("first_contact_measurement", "first native contact manifold", "first_native_contact_receipt"),
                    ("first_force_bearing_contact_measurement", "first force-bearing physical contact", "first_force_bearing_contact_receipt"))
    observations = {}
    receipt_schema = any("first_native_contact_receipt" in arm.get("arm", {})
                         for sample in rows for arm in sample.get("mechanics", {}).get("arms", []))
    for sample in rows:
        arms = sample.get("mechanics", {}).get("arms", [])
        if receipt_schema:
            for key, label, receipt_key in receipt_keys:
                for entry in arms:
                    receipt = entry.get("arm", {}).get(receipt_key) or {}
                    if receipt and (key not in observations or receipt["observation_physics_tick"] < observations[key][2]["observation_physics_tick"]):
                        observations[key] = (label, receipt.get("contacts", []), receipt, sample)
        else:
            contacts = [contact for entry in arms for contact in entry.get("arm", {}).get("contacts", [])]
            bearing = [contact for contact in contacts if vector_distance(contact.get("impulse_ns", [0, 0, 0]), [0, 0, 0]) > 1e-4]
            if any(entry.get("arm", {}).get("contact_count", 0) > 0 for entry in arms):
                observations.setdefault("first_contact_measurement", (receipt_keys[0][1], contacts, {}, sample))
            if bearing:
                observations.setdefault("first_force_bearing_contact_measurement", (receipt_keys[1][1], bearing, {}, sample))
    for key, (label, contacts, receipt, sample) in observations.items():
        tick = receipt.get("observation_physics_tick", sample["tick"])
        previous = retained.get(tick - 1)
        native_hull = receipt.get("hull_native_at_observation", {})
        current_speed = vector_distance(native_hull.get("linear_velocity_m_s", sample.get("velocity", [0, 0, 0])), [0, 0, 0])
        preceding_speed = vector_distance(previous["velocity"], [0, 0, 0]) if previous else None
        antecedents = [row.get("previous_tick_estimate", {}) for row in contacts if row.get("previous_tick_estimate", {}).get("available")]
        measurement = {"physics_tick": tick, "previous_physics_tick": previous.get("tick") if previous else None,
            "hull_speed_at_first_report_m_s": current_speed, "hull_speed_before_first_report_m_s": preceding_speed,
            "contacts": contacts, "native_previous_tick_contact_estimates": antecedents,
            "evidence_source": "persistent_native_receipt" if receipt else "highrate_scan_legacy_source",
            "native_receipt": receipt,
            "interpretation": "Hull speed is separate from material-point relative velocity. Native antecedents use one preceding fixed tick, not an exact time-of-impact callback. Predictive native manifold rows can have zero impulse; the force receipt declares its positive-impulse epsilon."}
        result[key] = measurement
        speed_passed = max(current_speed, preceding_speed if preceding_speed is not None else current_speed) <= .25
        result.setdefault("checks", []).append({"case": label + " follows braking to at most 0.25 m/s hull speed",
                                               "pass": speed_passed, "measured": measurement})
        if not speed_passed:
            result["status"] = "FAIL"
            result.setdefault("error", "Unsafe ordinary-input arrival exceeded the exploratory 0.25 m/s hull-speed envelope")
        largest = max((float(row["normal_closing_speed_m_s"]) for row in antecedents), default=None)
        point_passed = bool(contacts) and len(antecedents) == len(contacts) and largest is not None and largest <= .251
        result.setdefault("checks", []).append({
            "case": label + " has native antecedent normal closing speed at most 0.25 m/s plus 0.001 tolerance",
            "pass": point_passed, "measured_m_s": largest,
            "measurement_phase": "one preceding native physics tick; missing native evidence fails the gate"})
        if not point_passed:
            result["status"] = "FAIL"
            result.setdefault("error", "Native contact-point approach evidence is absent or exceeds the exploratory contact envelope")
        if key == "first_force_bearing_contact_measurement" and receipt and result.get("actual_arm_contact_before_grip"):
            prior_to_grip = receipt.get("gripped_at_observation") is False
            result["checks"].append({"case": "force-bearing physical contact preceded grip acquisition", "pass": prior_to_grip, "measured": receipt})
            if not prior_to_grip:
                result["status"] = "FAIL"
                result.setdefault("error", "Force-bearing contact first occurred after grip acquisition; this is not a compliant pre-grip landing")
    if result.get("actual_arm_contact_before_grip") and "first_force_bearing_contact_measurement" not in observations:
        result.setdefault("checks", []).append({"case": "actual contact claim retains a force-bearing native witness", "pass": False})
        result["status"] = "FAIL"
        result.setdefault("error", "Recorded arm contact never retained a force-bearing native impulse")


def qualify_push_release(result):
    """Check the actual fixed tick before the deliberate push-off release."""
    push = result.get("push_observation")
    if not push or "push_release_measurement" in result:
        return
    tick = push.get("release_event_tick")
    generation = result.get("course_initial_state", {}).get("spawn_generation")
    rows = {}
    for batch in result.get("instrumented_batches", []):
        for row in batch.get("payload", {}).get("samples", []):
            if row.get("generation") == generation and tick is not None and tick - 1 <= row.get("tick", -1) <= tick:
                rows[row["tick"]] = row
    before, released = rows.get((tick or 0) - 1), rows.get(tick)
    measurement = {"release_event_tick": tick, "generation": generation,
        "minimum_outward_m_s": .06, "source": "native tick immediately before ordinary O release"}
    passed = False
    if before and released:
        prior_arms = before.get("mechanics", {}).get("arms", [])
        next_arms = released.get("mechanics", {}).get("arms", [])
        if prior_arms and next_arms:
            prior = prior_arms[0].get("grip", {})
            after = next_arms[0].get("grip", {})
            event = after.get("last_event", {})
            course = before.get("arm_course", {})
            normal = course.get("normal_world", [0, 0, 1])
            velocity = before.get("velocity", [0, 0, 0])
            target = course.get("target_velocity_m_s", [0, 0, 0])
            outward = sum((float(velocity[i]) - float(target[i])) * float(normal[i]) for i in range(3))
            passed = (prior.get("active") is True and after.get("active") is False
                      and event.get("kind") == "released" and event.get("reason") == "operator"
                      and event.get("physics_tick") == tick and outward >= .06)
            measurement.update(outward_m_s=outward, before_grip_active=prior.get("active"),
                               after_grip_active=after.get("active"), release_event=event)
    result["push_release_measurement"] = measurement
    result.setdefault("checks", []).append({
        "case": "ordinary push release occurs with a valid grip and at least 0.06 m/s native outward motion",
        "pass": passed, "measured": measurement})
    if not passed:
        result["status"] = "FAIL"
        result.setdefault("error", "Push release lacked synchronized native outward-motion or deliberate-release evidence")


def qualify_free_flight_approach(result):
    """Require actual free flight until the completed pre-reach operating slew.

    The retained 66d846 run hit the asteroid with the hull during a weak
    retrograde burn. Its subsequent speed reduction cannot qualify propulsion
    braking. Observe the complete assembly at every fixed tick; arm-only
    contact receipts cannot detect that earlier hull collision.
    """
    if "free_flight_approach_measurement" in result:
        return
    start = result.get("continuous_start_tick")
    attitudes = result.get("esdf_operating_attitudes") or []
    end = attitudes[0].get("physics_tick") if attitudes else None
    generation = result.get("continuous_generation")
    rows = {}
    if isinstance(start, int) and isinstance(end, int) and end >= start:
        for batch in result.get("instrumented_batches", []):
            for row in batch.get("payload", {}).get("samples", []):
                if row.get("generation") == generation and start <= row.get("tick", -1) <= end:
                    rows[row["tick"]] = row
    complete = isinstance(start, int) and isinstance(end, int) and end >= start and len(rows) == end - start + 1
    missing_native = []
    contact_rows = []
    for tick in sorted(rows):
        row = rows[tick]
        assembly = row.get("mechanics", {}).get("assembly", {})
        if assembly.get("native_contacts_observed") is not True or not isinstance(assembly.get("environment_contact_count"), int):
            missing_native.append(tick)
        elif assembly["environment_contact_count"] != 0:
            contact_rows.append(row)
    first = contact_rows[0] if contact_rows else None
    measurement = {"start_tick": start, "end_tick": end, "generation": generation,
        "retained_ticks": len(rows), "expected_ticks": end - start + 1 if isinstance(start, int) and isinstance(end, int) else None,
        "all_native_ticks_retained": complete, "missing_native_contact_observations": len(missing_native),
        "environment_contact_ticks": len(contact_rows),
        "scope": "Continuous main travel, inertial coast, retrograde slew/burn and completed operating slew; explicit earlier course initialization excluded; hull and every mechanical link included",
        "first_environment_contact": None}
    if first:
        assembly = first["mechanics"]["assembly"]
        measurement["first_environment_contact"] = {
            "physics_tick": first["tick"], "position_m": first.get("position"),
            "velocity_m_s": first.get("velocity"), "hull_speed_m_s": vector_distance(first.get("velocity", [0, 0, 0]), [0, 0, 0]),
            "environment_contact_count": assembly.get("environment_contact_count"),
            "assembly_linear_momentum_ns": assembly.get("linear_momentum_ns"),
            "thruster_external_linear_impulse_ns": assembly.get("external_linear_impulse_ns"),
            "arm_contact_count": sum(int(a.get("arm", {}).get("contact_count", 0)) for a in first.get("mechanics", {}).get("arms", [])),
            "propulsion_management": first.get("propulsion_management", {})}
    passed = complete and bool(rows) and not missing_native and not contact_rows
    result["free_flight_approach_measurement"] = measurement
    result.setdefault("checks", []).append({
        "case": "main travel, retrograde braking and pre-reach slew remain continuously native contact-free",
        "pass": passed, "measured": measurement})
    if not passed:
        result["status"] = "FAIL"
        result.setdefault("error", "Free-flight approach has native environment contact or incomplete fixed-tick contact evidence")


def qualify_free_coast(result):
    """Qualify the complete released assembly in a contact-free native window.

    Hull velocity is not a conservation measurement while internal links move.
    Release, finite mechanical clearance, and the subsequent isolated coast are
    intentionally separate phases. Every retained fixed tick must be present.
    """
    qualify_push_release(result)
    request = result.get("free_coast_observation")
    if not request:
        return
    generation = result.get("course_initial_state", {}).get("spawn_generation")
    start, end = request["start_tick"], request["end_tick"]
    samples = {}
    for batch in result.get("instrumented_batches", []):
        for row in batch.get("payload", {}).get("samples", []):
            if row.get("generation") == generation and start <= row["tick"] <= end:
                samples[row["tick"]] = row
    rows = [samples[tick] for tick in sorted(samples)]
    assemblies = [row.get("mechanics", {}).get("assembly", {}) for row in rows]
    complete = len(rows) == end - start + 1 and end - start >= 180
    observed_clear = bool(assemblies) and all(
        assembly.get("native_contacts_observed") is True
        and assembly.get("environment_contact_count") == 0
        and assembly.get("active_grips") == 0 for assembly in assemblies)
    initial_assembly = result.get("course_initial_state", {}).get("arm_assembly", {})
    expected_ids = sorted(initial_assembly.get("body_ids", []))
    expected_mass = initial_assembly.get("total_mass_kg")
    complete_assembly = len(expected_ids) >= 4 and isinstance(expected_mass, (float, int)) and all(
        sorted(assembly.get("body_ids", [])) == expected_ids
        and abs(float(assembly.get("total_mass_kg", 0)) - expected_mass) <= .01 for assembly in assemblies)
    healthy_arms = bool(rows) and all(row.get("mechanics", {}).get("arms") and all(
        arm.get("arm", {}).get("enabled") is True and arm.get("arm", {}).get("body_count") == 3
        for arm in row["mechanics"]["arms"]) for row in rows)
    measurement = {"generation": generation, "start_tick": start, "end_tick": end,
        "duration_s": (end - start) / 60.0, "retained_samples": len(rows),
        "expected_samples": end - start + 1, "all_native_contacts_observed_clear": observed_clear,
        "expected_body_ids": expected_ids, "expected_assembly_mass_kg": expected_mass,
        "complete_assembly_retained": complete_assembly, "enabled_physical_arms_retained": healthy_arms,
        "scope": "Hull plus every physical arm body; isolated coast after finite retraction, not hull velocity or immediate release continuity"}
    momenta_present = bool(assemblies) and all(all(key in assembly for key in (
        "linear_momentum_ns", "external_linear_impulse_ns", "external_angular_impulse_world_nms"))
        for assembly in assemblies)
    checks = [("released coast retains every native fixed tick for at least three seconds", complete),
              ("released assembly stays continuously contact-free with every native body observed", observed_clear),
              ("released coast retains the complete original assembly with enabled physical arms", complete_assembly and healthy_arms)]
    if momenta_present:
        baseline = assemblies[0]
        for output, key in (("maximum_assembly_momentum_change_ns", "linear_momentum_ns"),
                            ("maximum_external_linear_impulse_change_ns", "external_linear_impulse_ns"),
                            ("maximum_external_angular_impulse_change_nms", "external_angular_impulse_world_nms")):
            measurement[output] = max(vector_distance(assembly[key], baseline[key]) for assembly in assemblies)
        measurement["assembly_mass_kg"] = baseline.get("total_mass_kg")
        checks.extend([
            ("contact-free coast applies no external translation or attitude impulse",
             measurement["maximum_external_linear_impulse_change_ns"] <= 1e-5
             and measurement["maximum_external_angular_impulse_change_nms"] <= 1e-5),
            ("contact-free complete-assembly momentum changes by at most 0.5 N s",
             measurement["maximum_assembly_momentum_change_ns"] <= .5)])
    else:
        checks.append(("native complete-assembly momentum and external-impulse ledger is present", False))
    result["free_coast_measurement"] = measurement
    for label, passed in checks:
        result.setdefault("checks", []).append({"case": label, "pass": passed, "measured": measurement})
    if not all(passed for _, passed in checks):
        result["status"] = "FAIL"
        result.setdefault("error", "Released coast did not satisfy continuous native contact and complete-assembly impulse predicates")


class ArmPilot(Pilot):
    @staticmethod
    def arm_from_state(state):
        collection = state.get("arms") or {}
        rows = collection.get("arms") or []
        selected = collection.get("selected_index", 0)
        return next((row for row in rows if row.get("index") == selected), {})

    def arm(self):
        return self.arm_from_state(self.state())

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
        while True:
            current = self.state()
            if current["physics_tick"] - start >= int(seconds * 60):
                break
            if predicate(current, self.arm_from_state(current)):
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
        expected_mode = "acro" if self.result.get("control_preset") == "esdf" else "manual"
        self.check("course starts in " + expected_mode + " flight", self.state().get("mode") == expected_mode, self.state().get("mode"))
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
            actual_contact = bool(arm.get("first_force_bearing_contact_receipt")) if "first_force_bearing_contact_receipt" in arm else \
                int(arm.get("contact_count", 0)) > 0 or float(arm.get("peak_contact_force_n", 0)) > 0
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
        # The retained c4dd run admitted 132 shrinking-reference ticks for a
        # nominal 120-tick hold: generic action logging happened before key-up.
        # Keep the same physical pull intent and release its ordinary key before
        # any diagnostic RPC or screenshot can prolong that command.
        pull_action = {"action": "bounded_mechanical_pull", "requested_ticks": 120,
                       "start": self.clock(), "authority": "ordinary BracketLeft; key-up precedes diagnostic logging"}
        pull_start = self.state()["physics_tick"]
        pull_action["tick"] = pull_start
        self.result["actions"].append(pull_action)
        self.keys.add("BracketLeft")
        self.page.keyboard.down("BracketLeft")
        try:
            remaining = min(40.0, self.deadline - time.monotonic())
            if remaining <= 0:
                raise TimeoutError("scenario wall budget exhausted during mechanical pull")
            self.page.wait_for_function("window.astromechaState && astromechaState.physics_tick >= "
                                        + str(pull_start + 120), timeout=remaining * 1000)
        finally:
            self.page.keyboard.up("BracketLeft")
            self.keys.discard("BracketLeft")
        pull_action["end"] = self.clock()
        pull_action["end_tick"] = self.state()["physics_tick"]
        self.checkpoint("08-pulled")
        after = self.state()
        self.check("pull retained physical attachment", self.arm().get("grip", {}).get("active", False))
        self.result["pull_observation"] = {"before": before, "after": after,
            "hull_displacement_m": vector_distance(before["position"], after["position"])}
        # A fixed button duration is not proof of push-off: retained inward
        # momentum can still dominate. Observe actual relative outward motion.
        push_before = self.state()
        push_start = push_before["physics_tick"]
        action = {"action": "physical_push_then_prompt_release", "start": self.clock(),
                  "tick": push_start, "minimum_outward_m_s": .06, "pilot_trigger_m_s": .06,
                  "authority": "ordinary BracketRight down/up followed immediately by O; screenshots follow release"}
        self.result["actions"].append(action)
        self.keys.add("BracketRight")
        self.page.keyboard.down("BracketRight")
        pushed = None
        # b8 Standard supplied 70 native ticks above the real .06 m/s release
        # requirement but peaked at .06896. A fabricated .075 pilot margin
        # missed that genuine physical window; use the unchanged native gate.
        try:
            pushed = self.tick_until(lambda state, row: state["physics_tick"] - push_start >= 30 and
                (not row.get("grip", {}).get("active", False) or self.outward_speed(state) >= .06), seconds=8)
        finally:
            self.page.keyboard.up("BracketRight")
            self.keys.discard("BracketRight")
        held = self.arm_from_state(pushed).get("grip", {}).get("active", False)
        # Retained 8aadd Chromium footage had already achieved 0.1045 m/s, then
        # spent ~116 physics ticks photographing/reading it before testing a
        # different later instant. Release now, while the physical push exists.
        if held and self.outward_speed(pushed) >= .06:
            self.page.keyboard.press("KeyO")
            at_release = self.wait("!astromechaState.arms.arms[0].grip.active", 15)
        else:
            at_release = self.state()
        action["end"] = self.clock()
        action["end_tick"] = at_release["physics_tick"]
        event = self.arm_from_state(at_release).get("grip", {}).get("last_event", {})
        self.result["push_observation"] = {"before": push_before, "pushed": pushed,
            "at_release_observation": at_release, "release_event_tick": event.get("physics_tick")}
        self.check("push retained physical attachment until deliberate release", held)
        self.check("physical push established outward relative momentum", self.outward_speed(pushed) >= .06, self.outward_speed(pushed))
        self.checkpoint("09-push-and-release")
        self.release_and_coast("10", release_receipt={"before": pushed, "at_observation": at_release})

    def release_and_coast(self, checkpoint_prefix, release_receipt=None):
        if release_receipt is None:
            before_release = self.state()
            self.action("press", "KeyO")
            at_release = self.wait("!astromechaState.arms.arms[0].grip.active", 15)
        else:
            before_release = release_receipt["before"]
            at_release = release_receipt["at_observation"]
        self.result["release_observation"] = {"before": before_release, "at_observation": at_release,
            "limitation": "Low-frequency browser snapshots do not resolve an instantaneous velocity jump. Native release continuity is qualified separately. Subsequent contact during mechanical clearance remains part of the recorded trajectory."}
        self.checkpoint(checkpoint_prefix + "a-physical-release")
        # Retained candidate485 footage showed the extended pad could continue
        # touching the rock after release. Retract through actual finite motors
        # before making any free-coast claim; no velocity or transform writes.
        self.hold("BracketLeft", 120)
        self.checkpoint(checkpoint_prefix + "b-actuated-clearance")
        self.result["free_coast_observation"] = self.wait_native_free_coast(self.state())
        state = self.state()
        self.result["release_observation"]["after_clear_coast"] = state
        self.check("release remained released", not self.arm().get("grip", {}).get("active", True))
        self.check("released coast used no main thrust", state.get("main_throttle", 1) == 0)
        self.checkpoint(checkpoint_prefix + "c-contact-free-coast")

    def wait_native_free_coast(self, initial):
        """Read and admit a native coast window after either legitimate release lifecycle."""
        start = initial["physics_tick"]
        generation = initial["spawn_generation"]
        while self.state()["physics_tick"] - start < 15 * 60:
            state = self.state()
            if state["spawn_generation"] != generation:
                raise AssertionError("scene generation changed during the separated-coast observation")
            # The retained 66d Standard low-rate observer declared clear one
            # callback before native tick6776 (one hull contact). Select a real
            # already-published consecutive native window online; do not trim
            # a failed requested window after capture or waive its first tick.
            window = self.page.evaluate("""p => {
                const batches=window.astromechaLabBatches || [];
                let expected=null, first=null, last=null, count=0;
                const snapshot=r => ({physics_tick:r.tick,spawn_generation:r.generation,
                    position:r.position,velocity:r.velocity,arm_course:r.arm_course,
                    arm_assembly:r.mechanics.assembly,source:'native_fixed_tick_observation'});
                for(let b=batches.length-1;b>=0;b--) {
                    const rows=batches[b].payload.samples || [];
                    for(let i=rows.length-1;i>=0;i--) {
                        const r=rows[i];
                        if(r.generation!==p.generation) continue;
                        if(r.tick<p.minimum_tick) return {ready:false,reason:'insufficient_native_duration',count};
                        if(expected!==null && r.tick>expected) continue;
                        if(expected!==null && r.tick!==expected) return {ready:false,reason:'native_tick_gap',count};
                        const a=(r.mechanics || {}).assembly || {};
                        if(a.native_contacts_observed!==true || a.environment_contact_count!==0 || a.active_grips!==0)
                            return {ready:false,reason:'native_contact_or_grip',tick:r.tick,count};
                        if(last===null) last=snapshot(r);
                        first=snapshot(r);count++;expected=r.tick-1;
                        if(count>=181) return {ready:true,start_tick:first.physics_tick,end_tick:last.physics_tick,
                            count,before:first,after:last};
                    }
                }
                return {ready:false,reason:'insufficient_native_duration',count};
            }""", {"generation": generation, "minimum_tick": start})
            if window.get("ready"):
                return {"start_tick": window["start_tick"],
                    "end_tick": window["end_tick"], "before": window["before"], "after": window["after"],
                    "native_samples_at_admission": window["count"],
                    "policy": "Online admission requires 181 contiguous same-generation native contact-free samples after finite clearance; unchanged complete-assembly impulse and every-tick predicates rechecked after capture"}
            self.ticks(6)
        raise TimeoutError("Finite arm retraction did not produce a continuously observed three-second contact-free coast")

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
        self.release_and_coast("09")
        self.check("swing release is disengaged", not self.arm().get("grip", {}).get("active", True))

    def orient_anchored_tool(self):
        """Use finite manual torque to bring visible material into the tool arc.

        The 66d Standard return grip left the starboard mount below the rock.
        Its infinite-plane intersections were empty space and pointer movement
        alone could not overcome the real 35-degree gimbal limit. Q and passive
        damping are intentionally unavailable while gripped; opposite ordinary
        attitude keys therefore arrest the measured angular rate explicitly.
        """
        original_mode = self.state().get("mode", "manual")
        keys = ("KeyV", "KeyC", "KeyA", "KeyG", "KeyW", "KeyR")
        record = {"start_tick": self.state()["physics_tick"], "trace": [],
                  "authority": "ordinary finite ESDF manual attitude keys and independent mouse; no pose or velocity writes"}
        self.result.setdefault("anchored_tool_attitude", []).append(record)
        for _ in range(4):
            if self.state().get("mode") == "precision":
                break
            self.action("press", "Tab")
            self.ticks(6)
        initial = self.arm().get("grip", {})
        center = initial.get("last_wrench", {}).get("target_center_world_m")
        if not center:
            raise AssertionError("anchored tool steering requires the observed material body centre")
        self.aim_world(center)
        sample = self.latest_sample()
        target_id = self.state()["arm_course"]["target_body_id"]
        point = sample.get("camera_ray_target") if sample.get("view_hit_id") == target_id else center
        offset = [point[i] - center[i] for i in range(3)]
        record["material_point_offset_from_body_center_m"] = offset
        start = self.state()["physics_tick"]
        try:
            while self.state()["physics_tick"] - start < 75 * 60:
                state, selected, sample = self.state(), self.arm(), self.latest_sample()
                grip = selected.get("grip", {})
                if not grip.get("active"):
                    raise AssertionError("finite anchored tool steering lost its physical grip")
                center = grip.get("last_wrench", {}).get("target_center_world_m", center)
                point = [center[i] + offset[i] for i in range(3)]
                muzzle = sample["muzzle_origin"]
                desired = [point[i] - muzzle[i] for i in range(3)]
                length = math.sqrt(sum(v * v for v in desired))
                desired = [v / max(length, 1e-9) for v in desired]
                quaternion = sample["hull_quaternion"]
                right, up, back = (rotate_vector(quaternion, v) for v in ([1, 0, 0], [0, 1, 0], [0, 0, 1]))
                forward = [-v for v in back]
                angle = math.acos(max(-1., min(1., sum(forward[i] * desired[i] for i in range(3)))))
                if angle < math.radians(12) and state["angular_speed"] < .025:
                    record.update(end_tick=state["physics_tick"], final_error_rad=angle, settled=True)
                    break
                axis = [forward[1] * desired[2] - forward[2] * desired[1],
                        forward[2] * desired[0] - forward[0] * desired[2],
                        forward[0] * desired[1] - forward[1] * desired[0]]
                size = math.sqrt(sum(v * v for v in axis))
                axis = [v * angle / max(size, 1e-9) for v in axis]
                wanted = set()
                for basis, positive, negative, roll in ((right, "KeyV", "KeyC", False),
                        (up, "KeyA", "KeyG", False), (back, "KeyW", "KeyR", True)):
                    error = sum(axis[i] * basis[i] for i in range(3))
                    rate = sum(sample["angular_velocity"][i] * basis[i] for i in range(3))
                    target_rate = 0.0 if roll else max(-.06, min(.06, error * .3))
                    difference = target_rate - rate
                    if abs(difference) > .01:
                        wanted.add(positive if difference > 0 else negative)
                for key in keys:
                    if key not in wanted and key in self.keys:
                        self.page.keyboard.up(key)
                        self.keys.discard(key)
                    elif key in wanted and key not in self.keys:
                        self.page.keyboard.down(key)
                        self.keys.add(key)
                if not record["trace"] or state["physics_tick"] - record["trace"][-1]["tick"] >= 30:
                    record["trace"].append({"tick": state["physics_tick"], "error_rad": angle,
                        "angular_speed_rad_s": state["angular_speed"], "keys": sorted(wanted),
                        "grip_load_ratio": grip.get("load_ratio"), "material_point_world_m": point})
                self.ticks(3)
            else:
                raise TimeoutError("finite manual anchored attitude did not establish a stable tool working direction")
        finally:
            for key in keys:
                if key in self.keys:
                    self.page.keyboard.up(key)
                    self.keys.discard(key)
            for _ in range(4):
                if self.state().get("mode") == original_mode:
                    break
                self.action("press", "Tab")
                self.ticks(6)
        # Firefox pointer-lock can report a stale absolute Playwright anchor
        # after a long attitude manoeuvre. One large ordinary mouse move can
        # therefore overshoot even though the requested world point is valid.
        # Re-project the same physical point from fresh observations and correct
        # it with ordinary mouse input until the actual mounted ray confirms the
        # unchanged target/arc predicate. No tool target or pose is assigned.
        confirmations = []
        observed = {}
        for correction in range(4):
            self.aim_world(point)
            self.ticks(3)
            observed = self.latest_sample() or {}
            valid = not observed.get("aim_limited", True) and observed.get("physical_hit_id") == target_id
            confirmations.append({"correction": correction, "physics_tick": observed.get("tick"),
                "requested_cursor_screen": observed.get("requested_cursor_screen"),
                "aim_limited": observed.get("aim_limited"), "muzzle_hit_id": observed.get("physical_hit_id"),
                "view_hit_id": observed.get("view_hit_id"), "camera_ray_target": observed.get("camera_ray_target"),
                "valid": valid})
            if valid:
                break
        record["final_aim_confirmations"] = confirmations
        return {"policy": "finite-manual-anchored-attitude", "requested_world_m": point,
            "physics_tick": observed.get("tick"), "aim_limited": observed.get("aim_limited"),
            "muzzle_hit_id": observed.get("physical_hit_id"), "camera_ray_target": observed.get("camera_ray_target"),
            "muzzle_origin": observed.get("muzzle_origin"), "target_body_id": target_id,
            "valid": not observed.get("aim_limited", True) and observed.get("physical_hit_id") == target_id,
            "ordinary_mouse_corrections": confirmations}

    def anchored_recoil(self):
        # Recoil candidate 44086ac retained the port contact reticle. The actual
        # starboard tool correctly refused to fire outside its 35 degree arc.
        # Retained 9000b403 footage showed that a far point behind the rock can
        # also project onto a near surface outside the mount's arc. Aim first
        # at its observed material plane along the actual hull-forward mount
        # direction, then retain the older independent search as a fallback.
        # Every attempt still requires the unchanged tool-arc and real-hit gates.
        trials = []
        searches = [("material-plane", x) for x in (0.0, .35, -.35)] + [
            ("historical-distant-patch", x) for x in (3.15, 2.0, 1.0, 0.0, -1.0)]
        for policy, offset_x in searches:
            sample = self.latest_sample()
            course = self.state().get("arm_course") or {}
            if policy == "material-plane":
                normal, surface = course.get("normal_world"), course.get("surface_world_m")
                if not normal or not surface:
                    continue
                # The selected industrial profile's authenticated physical
                # tool hardpoint is (3.15,-1.35,-.65), as in mecha_visual.gd.
                offset = rotate_vector(sample["hull_quaternion"], [3.15 + offset_x, -1.35, -.65])
                origin = [sample["position"][i] + offset[i] for i in range(3)]
                forward = rotate_vector(sample["hull_quaternion"], [0, 0, -1])
                divisor = sum(forward[i] * normal[i] for i in range(3))
                if divisor >= -.05:
                    continue
                distance = sum((surface[i] - origin[i]) * normal[i] for i in range(3)) / divisor
                if not 0 < distance < 60:
                    continue
                point = [origin[i] + forward[i] * distance - normal[i] * .02 for i in range(3)]
            else:
                offset = rotate_vector(sample["hull_quaternion"], [offset_x, -1.35, -20.0])
                point = [sample["position"][i] + offset[i] for i in range(3)]
            target_id = (self.state().get("arm_course") or {}).get("target_body_id")
            valid = False
            # Confirm each candidate from fresh pointer-lock observations. The
            # repeated calls are still ordinary mouse motion; they merely close
            # the browser-input loop before abandoning a physically valid point.
            for correction in range(3):
                self.aim_world(point)
                self.ticks(3)
                observed = self.latest_sample() or {}
                valid = not observed.get("aim_limited", True) and observed.get("physical_hit_id") == target_id
                trials.append({"policy": policy, "correction": correction, "requested_world_m": point,
                    "physics_tick": observed.get("tick"), "requested_cursor_screen": observed.get("requested_cursor_screen"),
                    "aim_limited": observed.get("aim_limited"), "muzzle_hit_id": observed.get("physical_hit_id"),
                    "view_hit_id": observed.get("view_hit_id"), "camera_ray_target": observed.get("camera_ray_target"),
                    "muzzle_origin": observed.get("muzzle_origin"), "target_body_id": target_id, "valid": valid})
                if valid:
                    break
            if valid:
                break
        self.result["recoil_aim_trials"] = trials
        if not any(trial["valid"] for trial in trials) and self.result.get("control_preset") == "esdf":
            trials.append(self.orient_anchored_tool())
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
    parser.add_argument("--control-preset", choices=["legacy", "esdf"], default="legacy",
                        help="Explicitly select the historical comparison or cumulative ESDF controls")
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
        "binding_profile": "candidate", "control_preset": args.control_preset,
        "status": "FAIL", "checks": [], "actions": [], "checkpoints": [],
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
            "scale": args.render_scale, "measure": "1", "telemetry": "high", "controls": args.control_preset})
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
            pilot_type = ArmPilot
            if args.control_preset == "esdf":
                from esdf_arm_pilot import ESDFArmPilot
                pilot_type = ESDFArmPilot
            pilot = pilot_type(page, result, args.output, time.monotonic() + args.max_wall + 240)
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
                    qualify_free_coast(result)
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
