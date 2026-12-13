"""Ordinary ESDF flight and finite articulated-contact pilot.

Only the public read-only observation is inspected. All commands below are actual
keyboard/mouse inputs. No game setter, pose, velocity, or hidden braking action is
called. The retained 84938c5 failed transit remains an independent adverse case.
"""
from __future__ import annotations

import math

from arm_pilot import ArmPilot, rotate_vector, vector_distance


def dot(a, b):
    return sum(float(x) * float(y) for x, y in zip(a, b))


def sub(a, b):
    return [float(x) - float(y) for x, y in zip(a, b)]


def scaled(a, scale):
    return [float(x) * scale for x in a]


def bounded(a, maximum):
    size = math.sqrt(dot(a, a))
    return scaled(a, min(1.0, maximum / max(size, 1e-12)))


def qualify_reacquisition(result):
    """Admit the second encounter from retained native fixed-tick evidence."""
    preparation = result.get("esdf_reacquisition_preparation", {})
    encounter = result.get("esdf_reacquisition", {})
    start = preparation.get("physics_tick")
    end = encounter.get("after", {}).get("physics_tick")
    generation = preparation.get("spawn_generation")
    rows = {}
    if start is not None and end is not None:
        for batch in result.get("instrumented_batches", []):
            for row in batch.get("payload", {}).get("samples", []):
                if row.get("generation") == generation and start <= row.get("tick", -1) <= end:
                    rows[row["tick"]] = row
    first = None
    for tick in sorted(rows):
        row = rows[tick]
        contacts = [contact for selected in row.get("mechanics", {}).get("arms", [])
                    for contact in selected.get("arm", {}).get("contacts", [])
                    if vector_distance(contact.get("impulse_ns", [0, 0, 0]), [0, 0, 0]) > 1e-6]
        if contacts:
            first = (row, contacts)
            break
    measurement = {"start_tick": start, "end_tick": end, "generation": generation,
                   "retained_ticks": len(rows), "source": "fresh native force-bearing contact after separated coast"}
    contiguous = start is not None and end is not None and len(rows) == end - start + 1
    measurement["all_native_ticks_retained"] = contiguous
    passed = False
    if first:
        row, contacts = first
        antecedents = [contact.get("previous_tick_estimate", {}) for contact in contacts]
        complete = all(entry.get("available") for entry in antecedents)
        closing = max((float(entry.get("normal_closing_speed_m_s", math.inf)) for entry in antecedents), default=math.inf)
        previous = rows.get(row["tick"] - 1)
        speed = vector_distance(row.get("velocity", [math.inf, 0, 0]), [0, 0, 0])
        preceding = vector_distance(previous["velocity"], [0, 0, 0]) if previous else math.inf
        measurement.update(physics_tick=row["tick"], contacts=contacts,
                           maximum_antecedent_normal_closing_m_s=closing,
                           hull_speed_m_s=speed, preceding_hull_speed_m_s=preceding,
                           interpretation="Native material-point antecedents reconstruct the preceding fixed tick; they are not exact time-of-impact measurements")
        passed = contiguous and complete and closing <= .251 and max(speed, preceding) <= .25
    result["reacquisition_contact_measurement"] = measurement
    result.setdefault("checks", []).append({
        "case": "fresh force-bearing reacquisition preserves the 0.25 m/s hull and native material-point approach envelope",
        "pass": passed, "measured": measurement})
    if not passed:
        result["status"] = "FAIL"
        result.setdefault("error", "Safe physical reacquisition evidence is absent or exceeds the retained contact envelope")


class ESDFArmPilot(ArmPilot):
    """A geometry-aware pilot of the same ordinary controls available to owners."""

    def engine(self):
        return self.state().get("propulsion_management", {})

    def select_reach(self):
        # Early extension before a long burn produced real reaction-driven hull
        # motion in the retained transit. Keep machinery stowed until arrival.
        if self.result.get("scenario") in ("transit", "cumulative") and not getattr(self, "_arrival_ready", False):
            self.result["deferred_reach"] = {"state": self.state(),
                "reason": "Stowed main travel and retrograde burn precede physical reach"}
            return
        self._select_reach_now()

    def _select_reach_now(self):
        state = self.state()
        surface = state.get("arm_course", {}).get("surface_world_m")
        if not surface:
            raise RuntimeError("contact course must expose its physical material surface")
        if not state.get("arms", {}).get("operation_mode"):
            self.action("press", "KeyU")
            self.wait("astromechaState.arms.operation_mode", 15)
        self.aim_world(surface)
        self.action("press", "KeyI")
        self.ticks(12)
        # The same documented I input toggles stow/reach. A previous release can
        # leave reach toggled on while explicit retraction ended its reference.
        if not self.arm().get("reach_reference", {}).get("tracking", False):
            self.action("press", "KeyI")
            self.ticks(12)
        self.wait("astromechaState.arms.arms[0].reach_reference.tracking", 15)
        self.result.setdefault("esdf_reach_requests", []).append(self.state())
        self.checkpoint("esdf-reaching-" + str(len(self.result["esdf_reach_requests"])))

    def set_throttle(self, requested):
        requested = max(.025, min(1.0, float(requested)))
        start = self.engine()
        if start.get("engaged"):
            self.action("press", "ShiftLeft")
            self.wait("!astromechaState.propulsion_management.engaged", 15)
        # Hold adjustment is observed, not a fixed wall-duration guess. Stop
        # well before zero; a subsequent fresh E can restore one finite step.
        value = float(self.engine().get("setpoint", .5))
        if abs(value - requested) > .018:
            key = "KeyE" if value < requested else "KeyD"
            self.action("down", key)
            try:
                comparison = ">=" if key == "KeyE" else "<="
                self.wait("astromechaState.propulsion_management.setpoint " + comparison + " " + str(requested), 30)
            finally:
                self.action("up", key)
        self.ticks(6)
        if float(self.engine().get("setpoint", 0)) < .008:
            self.action("press", "KeyE")
            self.ticks(6)
        self.check("ordinary adjustment retains a finite low throttle", .008 <= float(self.engine().get("setpoint", 0)) <= requested + .09,
                   {"requested": requested, "before": start, "after": self.engine()})

    def cut_engine(self):
        if self.engine().get("engaged"):
            self.action("press", "ShiftLeft")
            self.wait("!astromechaState.propulsion_management.engaged", 15)
        self.wait("astromechaState.propulsion_management.actual_output < .005", 20)

    def main_burn(self, speed):
        self.action("press", "ShiftLeft")
        self.wait("astromechaState.propulsion_management.engaged", 15)
        try:
            self.wait("astromechaState.speed >= " + str(speed), 90)
        finally:
            self.cut_engine()

    def retrograde_brake(self):
        before = self.state()
        self.action("down", "KeyX")
        try:
            self.wait("astromechaState.propulsion_management.retrograde.ready", 120)
            self.checkpoint("esdf-retrograde-ready")
            self.action("press", "ShiftLeft")
            self.wait("astromechaState.propulsion_management.engaged", 15)
            self.wait("!astromechaState.propulsion_management.engaged && astromechaState.propulsion_management.retrograde.blocked", 90)
            self.wait("astromechaState.propulsion_management.actual_output < .005", 20)
        finally:
            self.action("up", "KeyX")
        after = self.state()
        self.result["esdf_physical_retrograde"] = {"before": before, "after": after,
            "authority": "X finite attitude slew followed by explicit Shift main-engine burn; no B or reverse propulsion"}
        self.check("real retrograde main burn reduces travel speed", after["speed"] < before["speed"] * .5,
                   {"before": before["speed"], "after": after["speed"]})
        self.checkpoint("esdf-retrograde-cutoff")

    def face_operating_surface(self):
        course = self.state().get("arm_course", {})
        surface = course["surface_world_m"]
        # Aim a hull-centre operating point beside the port contact point. The
        # actual camera ray and Q alignment controller determine the attitude.
        point = [surface[0] + 3.05, surface[1] + .25, surface[2]]
        self.aim_world(point)
        self.action("down", "KeyQ")
        try:
            self.wait("astromechaState.alignment.active && astromechaState.alignment.error_rad < .02 && astromechaState.angular_speed < .03", 120)
            self.ticks(60)
        finally:
            self.action("up", "KeyQ")
        self.ticks(60)
        self.result.setdefault("esdf_operating_attitudes", []).append(self.state())
        self.checkpoint("esdf-contact-attitude")

    def _trim_keys(self, wanted):
        for key in ("KeyS", "KeyF", "Space", "KeyZ"):
            if key in wanted and key not in self.keys:
                self.action("down", key)
            elif key not in wanted and key in self.keys:
                self.action("up", key)

    def _clear_trim(self):
        self._trim_keys(set())

    def _trim_pulse(self, wanted):
        """Release ordinary inputs before the next telemetry/logging roundtrip.

        The retained Standard trial held keys across several synchronous browser
        reads and produced >.20 m/s transverse residual. Admission is observed
        on the real input command; no game callback or physical setter is used.
        """
        if not wanted:
            self.ticks(6)
            return
        row = {"action": "bounded_transverse_pulse", "keys": sorted(wanted),
               "start": self.clock(), "start_tick": self.state()["physics_tick"],
               "policy": "ordinary keydown, observe command admission, keyup before logging, finite spool clearance"}
        self.result["actions"].append(row)
        predicates = []
        for key in wanted:
            axis, sign = {"KeyS": (0, -1), "KeyF": (0, 1), "Space": (1, 1), "KeyZ": (1, -1)}[key]
            predicates.append("astromechaState.requested_translation[" + str(axis) + "] * " + str(sign) + " > .5")
        try:
            for key in sorted(wanted):
                self.keys.add(key)
                self.page.keyboard.down(key)
            self.page.wait_for_function("window.astromechaState && astromechaState.physics_tick > "
                + str(row["start_tick"]) + " && " + " && ".join(predicates), timeout=2000)
        finally:
            for key in sorted(wanted):
                self.page.keyboard.up(key)
                self.keys.discard(key)
        row["end"] = self.clock()
        row["end_tick"] = self.state()["physics_tick"]
        self.ticks(9)

    def _contact_approach(self, *, reacquisition=False):
        initial = self.state()
        initial_arm = self.arm().get("arm", {})
        initial_course = initial.get("arm_course", {})
        normal = initial_course.get("normal_world", [0, 0, 1])
        pad = initial_arm.get("pad_world_m", initial["position"])
        gap = max(0.0, dot(sub(pad, initial_course["surface_world_m"]), normal))
        # The flight budget follows the deliberately chosen low contact speed.
        # It is a new ESDF trajectory, not an extension of the failed W/B pilot.
        budget_s = min(220.0, max(60.0, gap / .10 + 40.0))
        start_tick = initial["physics_tick"]
        first_contact = None
        trace = []
        self.result.setdefault("esdf_approach_plans", []).append({"start_tick": start_tick,
            "initial_normal_gap_m": gap, "planned_closing_speed_m_s": .12,
            "simulation_budget_s": budget_s, "reacquisition": reacquisition,
            "policy": "Observed material-relative lateral/vertical trim plus deliberate low main propulsion; finite physical arm reach"})
        try:
            while self.state()["physics_tick"] - start_tick < budget_s * 60:
                state, selected = self.state(), self.arm()
                arm, grip = selected.get("arm", {}), selected.get("grip", {})
                candidate = grip.get("candidate", {})
                receipt = arm.get("first_force_bearing_contact_receipt") or {}
                contacts = arm.get("contacts") or []
                new_force_contact = any(vector_distance(contact.get("impulse_ns", [0, 0, 0]), [0, 0, 0]) > 1e-6 for contact in contacts)
                actual_contact = new_force_contact or bool(receipt and (not reacquisition or receipt.get("observation_physics_tick", -1) > start_tick))
                if actual_contact and first_contact is None:
                    first_contact = {"state": state, "clock": self.clock()}
                close_fragment = self.result.get("scenario") == "fragment" and float(candidate.get("distance_m", 999)) <= .06
                if candidate.get("available") and (first_contact is not None or close_fragment):
                    self._clear_trim()
                    self.cut_engine()
                    # A deliberate Manual transition makes subsequent complete-
                    # assembly coast an actual zero-external-wrench experiment.
                    if state.get("mode") != "manual":
                        for _ in range(4):
                            self.action("press", "Tab")
                            self.ticks(6)
                            if self.state().get("mode") == "manual":
                                break
                    self.action("press", "KeyO")
                    self.wait("astromechaState.arms.arms[0].grip.active", 20)
                    self.check("ESDF contact established a real bounded grip", self.arm().get("grip", {}).get("active", False))
                    self.check("main engine remains disengaged at grip", not self.engine().get("engaged") and self.engine().get("actual_output", 1) < .005)
                    result_key = "esdf_reacquisition" if reacquisition else "esdf_contact"
                    self.result[result_key] = {"before": initial, "first_contact": first_contact,
                        "after": self.state(), "trace": trace}
                    if not reacquisition:
                        self.result["first_physical_contact"] = first_contact
                        self.result["actual_arm_contact_before_grip"] = first_contact is not None
                        self.result["contact_before_grip"] = state
                    self.checkpoint("esdf-reacquired" if reacquisition else "esdf-grip-engaged")
                    return
                course = state.get("arm_course", {})
                normal = course.get("normal_world", [0, 0, 1])
                target_velocity = course.get("target_velocity_m_s", [0, 0, 0])
                surface = course["surface_world_m"]
                shoulder = arm.get("shoulder_world_m", state["position"])
                error = sub(surface, shoulder)
                tangent_error = sub(error, scaled(normal, dot(error, normal)))
                tangent_request = bounded(scaled(tangent_error, .05), .04)
                desired = [target_velocity[i] + tangent_request[i] - normal[i] * .12 for i in range(3)]
                sample = self.latest_sample()
                quaternion = sample["hull_quaternion"]
                right = rotate_vector(quaternion, [1, 0, 0])
                up = rotate_vector(quaternion, [0, 1, 0])
                correction = sub(desired, state["velocity"])
                dx, dy = dot(correction, right), dot(correction, up)
                wanted = set()
                if abs(dx) > .028:
                    wanted.add("KeyF" if dx > 0 else "KeyS")
                if abs(dy) > .028:
                    wanted.add("Space" if dy > 0 else "KeyZ")
                closing = -dot(sub(state["velocity"], target_velocity), normal)
                engine = state.get("propulsion_management", {})
                forward = rotate_vector(quaternion, [0, 0, -1])
                if engine.get("engaged") and (closing >= .105 or actual_contact or state["speed"] >= .19):
                    self.action("press", "ShiftLeft")
                elif not engine.get("engaged") and closing < .055 and not actual_contact and dot(forward, scaled(normal, -1)) > .7:
                    self.action("press", "ShiftLeft")
                if not trace or state["physics_tick"] - trace[-1]["tick"] >= 30:
                    trace.append({"tick": state["physics_tick"], "velocity_m_s": state["velocity"],
                        "normal_closing_m_s": closing, "tangent_error_m": tangent_error,
                        "trim_keys": sorted(wanted), "candidate": candidate,
                        "actual_force_contact": actual_contact, "main_engaged": engine.get("engaged", False)})
                self._trim_pulse(wanted)
        finally:
            self._clear_trim()
            self.cut_engine()
        self.result["esdf_failed_approach_trace"] = trace
        raise TimeoutError("ESDF material-relative approach did not establish bounded physical pad contact")

    def approach(self, transit=False):
        self.check("cumulative ordinary-input pilot selects ESDF", self.engine().get("preset") == "esdf")
        self.set_throttle(.05 if transit else .025)
        if transit:
            self.main_burn(.8)
            self.checkpoint("esdf-main-travel")
            self.ticks(60)
            self.retrograde_brake()
            self.face_operating_surface()
            self._arrival_ready = True
            self._select_reach_now()
        else:
            self.main_burn(.12)
        self.set_throttle(.025)
        self._contact_approach()

    def reacquire_contact(self):
        before = self.state()
        self.check("reacquisition begins physically released", not self.arm().get("grip", {}).get("active", True))
        self.check("reacquisition preserves the current scene generation", before["spawn_generation"] == self.result["course_initial_state"]["spawn_generation"])
        self.result["esdf_reacquisition_preparation"] = before
        # The retained Manual-only native experiment reacquired at an unsafe
        # material-point closing speed: real link reaction had rotated the hull.
        # Deliberately select finite Acro attitude control after the qualified
        # free coast, then physically turn back to an operating attitude with Q.
        for _ in range(4):
            if self.state().get("mode") == "acro":
                break
            self.action("press", "Tab")
            self.ticks(6)
        self.check("ordinary Tab selects finite Acro authority for the new approach", self.state().get("mode") == "acro")
        self.ticks(90)
        self.face_operating_surface()
        self.set_throttle(.025)
        # Pull/push leaves the old reach toggle active even after its material
        # reference is cleared. I stows it through finite actuators before a
        # fresh aim/reach request; no link or hull transform is assigned.
        self.action("press", "KeyI")
        self.ticks(60)
        self._select_reach_now()
        self._contact_approach(reacquisition=True)
        self.check("grip count proves a second physical acquisition", self.arm().get("grip", {}).get("acquisition_count", 0) >= 2)

    def swing_release(self):
        before = self.state()
        self.hold("KeyS", 90)
        self.ticks(120)
        self.checkpoint("esdf-one-anchor-swing")
        held = self.arm().get("grip", {}).get("active", False)
        self.result["swing_observation"] = {"before": before, "after": self.state(), "grip_retained": held,
            "external_input": "ordinary ESDF KeyS lateral thrust for 90 requested physics ticks"}
        self.check("one-anchor ESDF lateral manoeuvre retained grip", held)
        self.release_and_coast("esdf-swing")
