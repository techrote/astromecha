"""Ordinary ESDF flight and finite articulated-contact pilot.

Only the public read-only observation is inspected. All commands below are actual
keyboard/mouse inputs. No game setter, pose, velocity, or hidden braking action is
called. The retained 84938c5 failed transit remains an independent adverse case.
"""
from __future__ import annotations

import math
import time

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


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def tangent(a, normal):
    return sub(a, scaled(normal, dot(a, normal)))


def qualify_reacquisition(result):
    """Admit the exact pre-grip second encounter from retained native evidence.

    The earlier collector scanned the whole staging interval and could select an
    unrelated force-bearing contact long before the actual second acquisition.
    Tie the gate to the ordinary pilot's recorded first_contact state instead,
    then require the exact native contact tick and its preceding fixed tick.
    """
    preparation = result.get("esdf_reacquisition_preparation", {})
    encounter = result.get("esdf_reacquisition", {})
    approach = encounter.get("before", {})
    first_state = encounter.get("first_contact", {}).get("state", {})
    after = encounter.get("after", {})
    generation = preparation.get("spawn_generation")

    selected_arms = first_state.get("arms", {}).get("arms", [])
    contacts = [contact for selected in selected_arms
                for contact in selected.get("arm", {}).get("contacts", [])
                if vector_distance(contact.get("impulse_ns", [0, 0, 0]), [0, 0, 0]) > 1e-6]
    contact_ticks = sorted({int(contact["observation_physics_tick"]) for contact in contacts
                            if contact.get("observation_physics_tick") is not None})
    contact_tick = contact_ticks[0] if len(contact_ticks) == 1 else None

    rows = {}
    if contact_tick is not None:
        for batch in result.get("instrumented_batches", []):
            for row in batch.get("payload", {}).get("samples", []):
                tick = row.get("tick", -1)
                if row.get("generation") == generation and contact_tick - 1 <= tick <= contact_tick:
                    rows[tick] = row

    current = rows.get(contact_tick) if contact_tick is not None else None
    previous = rows.get(contact_tick - 1) if contact_tick is not None else None
    antecedents = [contact.get("previous_tick_estimate", {}) for contact in contacts]
    complete = bool(contacts) and all(entry.get("available") for entry in antecedents)
    closing = max((float(entry.get("normal_closing_speed_m_s", math.inf))
                   for entry in antecedents), default=math.inf)
    speed = vector_distance(current.get("velocity", [math.inf, 0, 0]), [0, 0, 0]) if current else math.inf
    preceding = vector_distance(previous.get("velocity", [math.inf, 0, 0]), [0, 0, 0]) if previous else math.inf

    first_tick = first_state.get("physics_tick")
    approach_tick = approach.get("physics_tick")
    after_tick = after.get("physics_tick")
    same_generation = (generation is not None
                       and first_state.get("spawn_generation") == generation
                       and approach.get("spawn_generation") == generation
                       and after.get("spawn_generation") == generation)
    pregrip = bool(selected_arms) and all(
        not selected.get("grip", {}).get("active", False) for selected in selected_arms)
    in_approach = (first_tick is not None and approach_tick is not None and after_tick is not None
                   and approach_tick <= first_tick <= after_tick)
    contemporaneous = (contact_tick is not None and first_tick is not None
                        and 0 <= first_tick - contact_tick <= 1)
    adjacent_native = current is not None and previous is not None

    measurement = {
        "generation": generation,
        "approach_start_tick": approach_tick,
        "first_contact_state_tick": first_tick,
        "contact_observation_tick": contact_tick,
        "after_grip_tick": after_tick,
        "contact_count": len(contacts),
        "contact_observation_ticks": contact_ticks,
        "pregrip_witness": pregrip,
        "same_generation": same_generation,
        "within_actual_contact_approach": in_approach,
        "contact_state_is_contemporaneous": contemporaneous,
        "adjacent_native_ticks_retained": adjacent_native,
        "maximum_antecedent_normal_closing_m_s": closing,
        "hull_speed_m_s": speed,
        "preceding_hull_speed_m_s": preceding,
        "contacts": contacts,
        "source": "recorded esdf_reacquisition.first_contact pre-grip witness plus exact adjacent native ticks",
        "interpretation": "Native material-point antecedents reconstruct the preceding fixed tick; missing or non-contemporaneous evidence fails the gate"
    }
    passed = (same_generation and pregrip and in_approach and contemporaneous
              and adjacent_native and complete and closing <= .251
              and max(speed, preceding) <= .25)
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
        if not state.get("arm_course", {}).get("surface_world_m"):
            raise RuntimeError("contact course must expose its physical material surface")
        if not state.get("arms", {}).get("operation_mode"):
            self.action("press", "KeyU")
            self.wait("astromechaState.arms.operation_mode", 15)
        # Retained f396 Standard refused both I requests with no_surface: the
        # second press repeated a missed camera ray after the moving-plane
        # manoeuvre. Re-aim at the current material and observe the real ray
        # before every fresh request. No attachment or reach setter is called.
        previous_deadline = self.deadline
        self.deadline = min(previous_deadline, time.monotonic() + 15)
        trials = self.result.setdefault("esdf_reach_admissions", [])
        attempt = 0
        try:
            while not self.arm().get("reach_reference", {}).get("tracking", False):
                if time.monotonic() >= self.deadline:
                    raise TimeoutError("ordinary re-aim did not establish a material reach within 15 seconds")
                state = self.state()
                course = state.get("arm_course", {})
                surface = course.get("surface_world_m")
                target_id = course.get("target_body_id")
                if not surface or not target_id:
                    raise RuntimeError("current physical material target is unavailable")
                # A small inward aim depth on later attempts keeps a boundary
                # point on the moving material's visible solid side. The real
                # camera ray still has to hit the actual target body.
                normal = course.get("normal_world", [0, 0, 0])
                point = [float(surface[i]) - float(normal[i]) * (.10 if attempt else 0.0)
                         for i in range(3)]
                self.aim_world(point)
                observed = self.latest_sample() or {}
                trial = {"attempt": attempt, "requested_world_m": point,
                         "physics_tick": observed.get("tick"), "target_body_id": target_id,
                         "view_hit_id": observed.get("view_hit_id"),
                         "camera_ray_target": observed.get("camera_ray_target")}
                trials.append(trial)
                attempt += 1
                if observed.get("view_hit_id") != target_id:
                    continue
                # I remains the public reach/stow toggle. Observe the actual
                # result before issuing another fresh, independently aimed I.
                self.action("press", "KeyI")
                self.ticks(12)
                after = self.state()
                trial["after"] = after.get("arms", {})
            self.result.setdefault("esdf_reach_requests", []).append(self.state())
            self.checkpoint("esdf-reaching-" + str(len(self.result["esdf_reach_requests"])))
        finally:
            self.deadline = previous_deadline

    def set_throttle(self, requested):
        requested = max(.025, min(1.0, float(requested)))
        start = self.engine()
        if start.get("engaged"):
            self.cut_engine()
        lower, upper = max(.015, requested - .015), min(1.0, requested + .015)
        record = {"requested": requested, "accepted_window": [lower, upper],
            "before": start, "ordinary_input_receipts": []}
        self.result.setdefault("esdf_throttle_selections", []).append(record)

        def released_adjustment(key, zero=False):
            before = self.engine()
            previous = before["adjustment"]
            count = "up_taps" if key == "KeyE" else "down_taps"
            row = {"action": "ordinary_throttle_adjustment", "key": key,
                "start": self.clock(), "start_tick": self.state()["physics_tick"],
                "policy": "single ordinary fresh press API; intentional zero-clamp hold only; key-up precedes logging and observation"}
            self.result["actions"].append(row)
            self.keys.add(key)
            released = False
            try:
                if zero:
                    self.page.keyboard.down(key)
                    # Clamp in standby, then make fresh finite E/D taps. A
                    # late release at zero cannot create a weak unintended
                    # setpoint such as the retained .008333 failed trial.
                    self.page.wait_for_function("astromechaState.propulsion_management.setpoint <= 0.000001", timeout=15000)
                else:
                    # Separate host down/up calls admitted 3--5 physical ticks
                    # in the retained b8 Chromium trial. One ordinary press
                    # removes the host roundtrip between the browser events.
                    # Actual held ticks are still measured below, never assumed
                    # to be zero or excluded from the unchanged low window.
                    self.page.keyboard.press(key, delay=0)
                    released = True
            finally:
                if not released:
                    self.page.keyboard.up(key)
                self.keys.discard(key)
            after = self.wait("astromechaState.propulsion_management.adjustment." + count + " > " + str(previous[count])
                + " && astromechaState.propulsion_management.adjustment.held_axis === 0", 15)["propulsion_management"]
            admitted = after["adjustment"]
            delta = .025 * ((admitted["up_taps"] - previous["up_taps"]) - (admitted["down_taps"] - previous["down_taps"]))
            delta += .35 * ((admitted["up_adjusting_s"] - previous["up_adjusting_s"]) - (admitted["down_adjusting_s"] - previous["down_adjusting_s"]))
            expected = max(0., min(1., float(before["setpoint"]) + delta))
            if abs(float(after["setpoint"]) - expected) > .00001:
                raise AssertionError("ordinary throttle admission disagrees with tap and physical-time arithmetic")
            row.update(end=self.clock(), end_tick=self.state()["physics_tick"])
            record["ordinary_input_receipts"].append({"key": key, "before": before,
                "after": after, "expected_setpoint": expected})
            return float(after["setpoint"])

        value = float(self.engine().get("setpoint", .5))
        if not lower <= value <= upper:
            value = released_adjustment("KeyD", zero=True)
            for _ in range(12):
                if lower <= value <= upper:
                    break
                value = released_adjustment("KeyE" if value < lower else "KeyD")
        after = self.engine()
        record["after"] = after
        self.check("ordinary adjustment admits the planned low-throttle window", lower <= float(after["setpoint"]) <= upper,
                   record)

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

    def _trim_pulse(self, wanted, dwell_ticks=0):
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
               "planned_additional_dwell_ticks": dwell_ticks,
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
            if dwell_ticks:
                admitted_tick = self.page.evaluate("astromechaState.physics_tick")
                self.page.wait_for_function("astromechaState.physics_tick >= "
                    + str(admitted_tick + dwell_ticks), timeout=3000)
                row["admitted_tick"] = admitted_tick
        finally:
            for key in sorted(wanted):
                self.page.keyboard.up(key)
                self.keys.discard(key)
        row["end"] = self.clock()
        row["end_tick"] = self.state()["physics_tick"]
        self.ticks(9)

    def _material_body(self, state, sample):
        course = state["arm_course"]
        observed = sample["arm_course"]
        if (sample["generation"] != state["spawn_generation"]
                or observed["target_body_id"] != course["target_body_id"]
                or observed["target_generation"] != course["target_generation"]):
            raise AssertionError("material frame observation identity changed")
        for body in sample["mechanics"]["closed_system"]["bodies"]:
            if body["id"] == course["target_body_id"]:
                return body
        raise AssertionError("current native material body is absent")

    def _material_point_velocity(self, state, sample, point):
        body = self._material_body(state, sample)
        turn = cross(body["angular_velocity_rad_s"], sub(point, body["center_world_m"]))
        return [body["linear_velocity_m_s"][i] + turn[i] for i in range(3)]

    def _plane_motion(self, state, sample, shoulder, up):
        """Differentiate the actual moving-plane shoulder error, including rotation."""
        course = state["arm_course"]
        normal, surface = course["normal_world"], course["surface_world_m"]
        body = self._material_body(state, sample)
        normal_rate = cross(body["angular_velocity_rad_s"], normal)
        up_rate = cross(sample["angular_velocity"], up)
        shoulder_turn = cross(sample["angular_velocity"], sub(shoulder, state["position"]))
        shoulder_velocity = [state["velocity"][i] + shoulder_turn[i] for i in range(3)]
        surface_velocity = self._material_point_velocity(state, sample, surface)
        offset = [surface[i] + up[i] * 1.2 - shoulder[i] for i in range(3)]
        error = tangent(offset, normal)
        # For P=I-n*n^T, tangent(Pdot*offset)=-ndot*(n.dot(offset)).
        # velocity is minus the tangent derivative of error, so positive
        # velocity along error is progress towards the actual rotating plane.
        relative = tangent([shoulder_velocity[i] - surface_velocity[i] - up_rate[i] * 1.2
                            for i in range(3)], normal)
        velocity = [relative[i] + normal_rate[i] * dot(normal, offset) for i in range(3)]
        return error, velocity

    def _arrest_outward_drift(self):
        """Use deliberate inward main propulsion while the stowed assembly is clear."""
        self.set_throttle(.025)
        before, sample = self.state(), self.latest_sample()
        normal = before["arm_course"]["normal_world"]
        outward = dot(sub(before["velocity"], self._material_point_velocity(before, sample, before["position"])), normal)
        record = {"before": before, "initial_outward_m_s": outward,
                  "policy": "ordinary inward main burn arrests outward drift before transverse staging",
                  "trace": []}
        self.result.setdefault("esdf_staging_outward_arrests", []).append(record)
        if outward <= .04:
            record.update(after=before, burn_required=False)
            return
        self.check("outward arrest begins facing the clear material plane",
                   -dot(before["hull_forward"], normal) > math.cos(math.radians(5)))
        self.page.keyboard.press("ShiftLeft", delay=0)
        try:
            self.wait("astromechaState.propulsion_management.engaged", 15)
            while True:
                state, sample = self.state(), self.latest_sample()
                course = state["arm_course"]
                outward = dot(sub(state["velocity"], self._material_point_velocity(state, sample, state["position"])), course["normal_world"])
                gap = dot(sub(state["position"], course["surface_world_m"]), course["normal_world"])
                record["trace"].append({"tick": state["physics_tick"], "outward_m_s": outward, "gap_m": gap})
                if (gap < 7 or state["arm_assembly"].get("native_contacts_observed") is not True
                        or state["arm_assembly"].get("environment_contact_count") != 0):
                    raise AssertionError("ordinary outward arrest lost physical standoff")
                # At the planned .025 setpoint, whole-assembly acceleration is
                # .10 m/s² and full spool-down contributes ~.018 m/s. Leave
                # measured browser release time plus that physical tail before
                # zero; inspect the actual residual after the burn below.
                if outward <= .06:
                    break
                if state["physics_tick"] - before["physics_tick"] > 20 * 60:
                    raise TimeoutError("ordinary main burn did not arrest outward separation")
                self.ticks(3)
        finally:
            cut_before = self.state()
            if cut_before["propulsion_management"].get("engaged"):
                self.page.keyboard.press("ShiftLeft", delay=0)
                # A raw cut followed by cut_engine() could read the previous
                # published engaged state and issue a second Shift, restoring
                # propulsion. Admit this one ordinary cut before reading the
                # physical spool tail; never issue a second toggle here.
                cut_after = self.wait("!astromechaState.propulsion_management.engaged && astromechaState.physics_tick > "
                                      + str(cut_before["physics_tick"]), 15)
                record["main_cut_receipt"] = {"before_tick": cut_before["physics_tick"],
                    "after_tick": cut_after["physics_tick"],
                    "after": cut_after["propulsion_management"], "ordinary_shift_presses": 1}
        self.wait("astromechaState.propulsion_management.actual_output < .005", 20)
        after, sample = self.state(), self.latest_sample()
        final_outward = dot(sub(after["velocity"], self._material_point_velocity(after, sample, after["position"])), after["arm_course"]["normal_world"])
        record.update(after=after, final_outward_m_s=final_outward, burn_required=True)
        self.check("staging main burn leaves bounded near-zero material-plane separation speed",
                   -.02 <= final_outward <= .06, {"initial_outward_m_s": record["initial_outward_m_s"],
                                                  "final_outward_m_s": final_outward})

    def _flight_mode(self, requested):
        for _ in range(4):
            if self.state().get("mode") == requested:
                return
            self.action("press", "Tab")
            self.ticks(6)
        raise AssertionError("ordinary Tab did not select " + requested)

    def _normal_attitude(self):
        """Finite ordinary attitude inputs face the material plane, not its oblique LOS.

        Q's deliberate line-of-sight alignment remains part of the initial
        approach. After a swing below the work face, that LOS can be steeply
        oblique. Read-only geometry guides normal A/G and C/V pilot inputs here.
        """
        self._flight_mode("precision")
        start = self.state()["physics_tick"]
        keys = ("KeyA", "KeyG", "KeyC", "KeyV")
        trace = []
        record = {"start_tick": start, "trace": trace, "completed": False}
        self.result.setdefault("esdf_normal_attitudes", []).append(record)
        try:
            while self.state()["physics_tick"] - start < 75 * 60:
                state, sample = self.state(), self.latest_sample()
                normal = sample["arm_course"]["normal_world"]
                quaternion = sample["hull_quaternion"]
                right, up, forward = (rotate_vector(quaternion, v) for v in ([1, 0, 0], [0, 1, 0], [0, 0, -1]))
                desired = scaled(normal, -1)
                angle = math.acos(max(-1., min(1., dot(forward, desired))))
                angular = sample["angular_velocity"]
                angular_speed = math.sqrt(dot(angular, angular))
                if angle < math.radians(2.5) and angular_speed < .035:
                    record.update(end_tick=state["physics_tick"], error_rad=angle, completed=True)
                    return
                axis = cross(forward, desired)
                size = math.sqrt(dot(axis, axis))
                axis = scaled(axis, angle / size) if size > 1e-7 else scaled(up, angle)
                wanted = set()
                candidates = []
                acceleration = .22 * .24
                for command_axis, basis, positive, negative in ((0, right, "KeyV", "KeyC"), (1, up, "KeyA", "KeyG")):
                    error, rate = dot(axis, basis), dot(angular, basis)
                    # Actual Precision keeps its existing .24 finite authority.
                    # The failed Chromium Acro pilot held commands across long
                    # reads and crossed <.5 degree at .23 rad/s. Release every
                    # pulse before telemetry, then let selected-mode damping act.
                    stop = rate * rate / (2 * acceleration) + abs(rate) * .35 + .012
                    if abs(error) > .018 and not (error * rate > 0 and abs(error) <= stop):
                        candidates.append((abs(error), command_axis, positive if error > 0 else negative, 1 if error > 0 else -1))
                dwell = 0
                if candidates:
                    magnitude, command_axis, key, sign = max(candidates)
                    wanted.add(key)
                    dwell = int(60 * min(.8, max(0., .45 * math.sqrt(magnitude / acceleration) - .12)))
                    try:
                        self.keys.add(key)
                        self.page.keyboard.down(key)
                        self.page.wait_for_function("astromechaState.requested_rotation[" + str(command_axis)
                            + "] * " + str(sign) + " > .5", timeout=2000)
                        admitted = self.page.evaluate("astromechaState.physics_tick")
                        if dwell:
                            self.page.wait_for_function("astromechaState.physics_tick >= " + str(admitted + dwell), timeout=3000)
                    finally:
                        self.page.keyboard.up(key)
                        self.keys.discard(key)
                if not trace or state["physics_tick"] - trace[-1]["tick"] >= 30:
                    trace.append({"tick": state["physics_tick"], "error_rad": angle,
                        "angular_speed_rad_s": angular_speed, "keys": sorted(wanted),
                        "mode": "precision", "additional_dwell_ticks": dwell})
                self.ticks(9)
        finally:
            for key in keys:
                if key in self.keys:
                    self.page.keyboard.up(key)
                    self.keys.discard(key)
        raise TimeoutError("ordinary finite attitude inputs did not acquire the work-face normal")

    def _staged_reacquisition(self):
        """Recover clear, near-normal working geometry before spending axial distance."""
        self.cut_engine()
        self._flight_mode("acro")
        if self.arm().get("arm", {}).get("state") != "stowed":
            self.action("press", "KeyI")
            self.wait("astromechaState.arms.arms[0].arm.state === 'stowed'", 15)
        self.ticks(60)
        state = self.state()
        course = state["arm_course"]
        normal = course["normal_world"]
        hull_gap = dot(sub(state["position"], course["surface_world_m"]), normal)
        outward = dot(sub(state["velocity"], course["target_velocity_m_s"]), normal)
        # A stowed industrial arm plus shoulder sweeps less than six metres
        # from the hull origin. Preserve a real clear envelope before slewing.
        clearance = 7.0
        coast_budget = min(180., max(15., max(0., clearance - hull_gap) / max(.02, outward) + 20.))
        coast_start = state["physics_tick"]
        clear = False
        radius = math.inf
        while True:
            arm = self.arm()["arm"]
            assembly = state.get("arm_assembly", {})
            radius = vector_distance(arm["pad_world_m"], state["position"])
            clear = assembly.get("native_contacts_observed") is True and assembly.get("environment_contact_count") == 0
            if hull_gap >= clearance and clear and radius < 6.0 and float(arm.get("constraint_error_m", math.inf)) < .15 and state["angular_speed"] < .05:
                break
            if state["physics_tick"] - coast_start > coast_budget * 60:
                raise TimeoutError("deliberate outward coast did not establish stowed attitude clearance")
            self.ticks(12)
            state = self.state()
            course = state["arm_course"]
            hull_gap = dot(sub(state["position"], course["surface_world_m"]), course["normal_world"])
        self.result["esdf_staging_clearance"] = {"start_tick": coast_start,
            "end_tick": state["physics_tick"], "hull_normal_gap_m": hull_gap,
            "native_contact_free": clear, "measured_pad_radius_m": radius,
            "native_constraint_error_m": arm["constraint_error_m"],
            "simulation_budget_s": coast_budget, "main_engaged": self.engine().get("engaged")}
        # A slowly moving target can rotate its plane while the transverse
        # manoeuvre runs. Reassess the real normal before extending the arm.
        for stage_pass in range(3):
            self._normal_attitude()
            self._arrest_outward_drift()
            self._flight_mode("precision")
            initial = self.state()
            arm = self.arm()["arm"]
            normal = initial["arm_course"]["normal_world"]
            up = rotate_vector(self.latest_sample()["hull_quaternion"], [0, 1, 0])
            goal = [initial["arm_course"]["surface_world_m"][i] + tangent(up, normal)[i] * 1.2 for i in range(3)]
            distance = math.sqrt(dot(tangent(sub(goal, arm["shoulder_world_m"]), normal), tangent(sub(goal, arm["shoulder_world_m"]), normal)))
            # Deliberately selected Precision uses existing finite .24 authority.
            # Budget actual transverse travel and acceleration, separately from
            # the later axial approach. No grip distance/speed bound changes.
            budget = min(240., max(45., distance / .065 + 35.))
            trace = []
            stage_record = {"pass": stage_pass, "start_tick": initial["physics_tick"],
                "initial_tangential_error_m": distance, "simulation_budget_s": budget,
                "trace": trace, "settled": False}
            self.result.setdefault("esdf_transverse_staging", []).append(stage_record)
            settled = None
            while self.state()["physics_tick"] - initial["physics_tick"] < budget * 60:
                state, sample, selected = self.state(), self.latest_sample(), self.arm()
                course, arm = state["arm_course"], selected["arm"]
                normal = course["normal_world"]
                right, up = (rotate_vector(sample["hull_quaternion"], v) for v in ([1, 0, 0], [0, 1, 0]))
                goal = [course["surface_world_m"][i] + tangent(up, normal)[i] * 1.2 for i in range(3)]
                error, velocity = self._plane_motion(state, sample, arm["shoulder_world_m"], up)
                remaining, speed = math.sqrt(dot(error, error)), math.sqrt(dot(velocity, velocity))
                if remaining < .45 and speed < .035:
                    settled = state
                    break
                desired = [0., 0., 0.] if remaining < .30 else bounded(scaled(error, .16), .14)
                correction = sub(desired, velocity)
                wanted = set()
                pulse_seconds = []
                for basis, positive, negative, acceleration in ((right, "KeyF", "KeyS", .096), (up, "Space", "KeyZ", .072)):
                    amount = dot(correction, basis)
                    if abs(amount) > .018:
                        wanted.add(positive if amount > 0 else negative)
                        pulse_seconds.append(min(.6, max(0., (abs(amount) - .018) / acceleration - .20)))
                if not trace or state["physics_tick"] - trace[-1]["tick"] >= 30:
                    trace.append({"tick": state["physics_tick"], "tangential_error_m": remaining,
                        "tangential_speed_m_s": speed, "keys": sorted(wanted),
                        "hull_normal_gap_m": dot(sub(state["position"], course["surface_world_m"]), normal)})
                # The failed Chromium pilot spent ~1.5 s between admission-only
                # pulses and achieved only .03--.05 m/s. A finite dwell supplies
                # the planned velocity using existing Precision authority; the
                # smallest demanded axis bounds a simultaneous pulse. Contact
                # approach retains the original brief-pulse policy.
                self._trim_pulse(wanted, int(60 * min(pulse_seconds)) if pulse_seconds else 0)
            stage_record["settled"] = settled is not None
            if settled is None:
                raise TimeoutError("finite Precision trim did not position and arrest transverse reacquisition motion")
            alignment = -dot(settled["hull_forward"], settled["arm_course"]["normal_world"])
            if alignment > math.cos(math.radians(5)):
                self.check("reacquisition is staged with arrested transverse motion and near-normal attitude", True,
                    {"tangential_error_m": remaining, "tangential_speed_m_s": speed, "normal_alignment": alignment})
                self.checkpoint("esdf-staged-reacquisition")
                return
        raise TimeoutError("moving work plane did not remain aligned during finite transverse staging")

    def _contact_approach(self, *, reacquisition=False):
        initial = self.state()
        initial_arm = self.arm().get("arm", {})
        initial_course = initial.get("arm_course", {})
        normal = initial_course.get("normal_world", [0, 0, 1])
        pad = initial_arm.get("pad_world_m", initial["position"])
        gap = max(0.0, dot(sub(pad, initial_course["surface_world_m"]), normal))
        # The flight budget follows the deliberately chosen low contact speed.
        # It is a new ESDF trajectory, not an extension of the failed W/B pilot.
        tangent_distance = math.sqrt(dot(tangent(sub(initial_course["surface_world_m"], initial_arm["shoulder_world_m"]), normal), tangent(sub(initial_course["surface_world_m"], initial_arm["shoulder_world_m"]), normal)))
        budget_s = min(240.0, max(60.0, gap / .10 + (tangent_distance / .04 if reacquisition else 0.) + 40.0))
        start_tick = initial["physics_tick"]
        first_contact = None
        trace = []
        self.result.setdefault("esdf_approach_plans", []).append({"start_tick": start_tick,
            "initial_normal_gap_m": gap, "planned_closing_speed_m_s": .08,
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
                sample = self.latest_sample()
                quaternion = sample["hull_quaternion"]
                right = rotate_vector(quaternion, [1, 0, 0])
                up = rotate_vector(quaternion, [0, 1, 0])
                # The stowed port machinery's working shoulder is 1.2 m above
                # its pad in the local operating plane. Preserve that geometry
                # after mechanical transit rather than reaching obliquely up
                # from several metres below the material.
                goal = [surface[i] + tangent(up, normal)[i] * 1.2 for i in range(3)] if reacquisition else surface
                tangent_error = tangent(sub(goal, shoulder), normal)
                tangent_request = bounded(scaled(tangent_error, .05), .04)
                # Axial desired velocity cannot be supplied by ESDF RCS. Its
                # projection used to cancel necessary upward trim when tilted.
                correction = sub(tangent_request, tangent(sub(state["velocity"], target_velocity), normal))
                dx, dy = dot(correction, right), dot(correction, up)
                wanted = set()
                if abs(dx) > .028:
                    wanted.add("KeyF" if dx > 0 else "KeyS")
                if abs(dy) > .028:
                    wanted.add("Space" if dy > 0 else "KeyZ")
                closing = -dot(sub(state["velocity"], target_velocity), normal)
                engine = state.get("propulsion_management", {})
                forward = rotate_vector(quaternion, [0, 0, -1])
                # Hosted Chromium can advance many native ticks between browser
                # observations. Cut the low-throttle burn well before the physical
                # 0.25 m/s admission envelope so input/observer latency and the
                # real spool tail cannot turn a nominally slow approach into an
                # unsafe first pad strike. This changes only ordinary pilot timing.
                if engine.get("engaged") and (closing >= .06 or actual_contact or state["speed"] >= .14):
                    self.action("press", "ShiftLeft")
                elif not engine.get("engaged") and closing < .02 and not actual_contact and dot(forward, scaled(normal, -1)) > .7:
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
            state = self.state()
            course = state["arm_course"]
            gap = dot(sub(state["position"], course["surface_world_m"]), course["normal_world"])
            assembly = state.get("arm_assembly", {})
            self.check("retrograde arrival preserves physical standoff before the operating slew",
                gap >= 7.0 and assembly.get("native_contacts_observed") is True
                and assembly.get("environment_contact_count") == 0,
                {"hull_normal_gap_m": gap, "assembly": assembly,
                 "actual_retained_throttle": self.engine().get("setpoint")})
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
        self._staged_reacquisition()
        self.set_throttle(.025)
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
