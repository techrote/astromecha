"""Controls for evidence that can otherwise mistake a hidden impact for coast."""
import unittest

from arm_pilot import qualify_first_contact, qualify_free_coast


def trace():
    rows = []
    for tick in range(100, 281):
        rows.append({"tick": tick, "generation": 3, "mechanics": {"arms": [{"arm": {"enabled": True, "body_count": 3}}], "assembly": {
            "native_contacts_observed": True, "environment_contact_count": 0,
            "active_grips": 0, "total_mass_kg": 14000, "body_ids": [1, 2, 3, 4],
            "linear_momentum_ns": [1400, 0, .001 * (tick - 100)],
            "external_linear_impulse_ns": [0, 0, 0],
            "external_angular_impulse_world_nms": [0, 0, 0]}}})
    return {"status": "SCRIPT_COMPLETE", "course_initial_state": {"spawn_generation": 3,
            "arm_assembly": {"body_ids": [1, 2, 3, 4], "total_mass_kg": 14000}},
            "free_coast_observation": {"start_tick": 100, "end_tick": 280},
            "instrumented_batches": [{"payload": {"samples": rows}}]}


class ContactFreeCoastEvidence(unittest.TestCase):
    def test_full_contiguous_observed_coast_passes(self):
        result = trace()
        qualify_free_coast(result)
        self.assertEqual(result["status"], "SCRIPT_COMPLETE")
        self.assertTrue(all(row["pass"] for row in result["checks"]))
        self.assertAlmostEqual(result["free_coast_measurement"]["maximum_assembly_momentum_change_ns"], .18)

    def test_missing_tick_cannot_hide_a_collision(self):
        result = trace()
        result["instrumented_batches"][0]["payload"]["samples"].pop(80)
        qualify_free_coast(result)
        self.assertEqual(result["status"], "FAIL")

    def test_one_native_contact_or_unknown_body_invalidates_window(self):
        for key, value in (("environment_contact_count", 1), ("native_contacts_observed", False), ("active_grips", 1)):
            with self.subTest(key=key):
                result = trace()
                result["instrumented_batches"][0]["payload"]["samples"][80]["mechanics"]["assembly"][key] = value
                qualify_free_coast(result)
                self.assertEqual(result["status"], "FAIL")

    def test_endpoint_cancellation_does_not_hide_external_force_or_torque(self):
        for key in ("external_linear_impulse_ns", "external_angular_impulse_world_nms"):
            with self.subTest(key=key):
                result = trace()
                result["instrumented_batches"][0]["payload"]["samples"][80]["mechanics"]["assembly"][key] = [0, 1, 0]
                qualify_free_coast(result)
                self.assertEqual(result["status"], "FAIL")

    def test_internal_assembly_momentum_error_is_not_hidden_by_endpoint(self):
        result = trace()
        result["instrumented_batches"][0]["payload"]["samples"][80]["mechanics"]["assembly"]["linear_momentum_ns"] = [1401, 0, 0]
        qualify_free_coast(result)
        self.assertEqual(result["status"], "FAIL")

    def test_retired_link_or_disabled_arm_cannot_become_false_free_coast(self):
        result = trace()
        row = result["instrumented_batches"][0]["payload"]["samples"][80]["mechanics"]
        row["assembly"]["body_ids"] = [1, 2, 3]
        row["assembly"]["total_mass_kg"] = 13900
        row["arms"][0]["arm"]["enabled"] = False
        qualify_free_coast(result)
        self.assertEqual(result["status"], "FAIL")


class ContactArrivalEvidence(unittest.TestCase):
    def contact_trace(self):
        result = {"status": "SCRIPT_COMPLETE", "course_initial_state": {"spawn_generation": 3},
                  "actual_arm_contact_before_grip": True, "instrumented_batches": [{"payload": {"samples": []}}]}
        for tick, impulse in ((99, None), (100, 0), (101, 2.0)):
            contacts = [] if impulse is None else [{"impulse_ns": [0, 0, impulse],
                "previous_tick_estimate": {"available": True, "normal_closing_speed_m_s": .14}}]
            result["instrumented_batches"][0]["payload"]["samples"].append({"tick": tick, "generation": 3,
                "velocity": [0, 0, -.14], "mechanics": {"arms": [{"arm": {"contact_count": len(contacts), "contacts": contacts}}]}})
        return result

    def test_predictive_manifold_and_force_bearing_contact_are_distinct(self):
        result = self.contact_trace()
        qualify_first_contact(result)
        self.assertEqual(result["status"], "SCRIPT_COMPLETE")
        self.assertEqual(result["first_contact_measurement"]["physics_tick"], 100)
        self.assertEqual(result["first_force_bearing_contact_measurement"]["physics_tick"], 101)

    def test_missing_native_antecedent_does_not_silently_drop_predicate(self):
        result = self.contact_trace()
        result["instrumented_batches"][0]["payload"]["samples"][1]["mechanics"]["arms"][0]["arm"]["contacts"][0]["previous_tick_estimate"] = {"available": False}
        qualify_first_contact(result)
        self.assertEqual(result["status"], "FAIL")

    def test_slow_hull_does_not_hide_fast_rotating_contact_point(self):
        result = self.contact_trace()
        result["instrumented_batches"][0]["payload"]["samples"][2]["mechanics"]["arms"][0]["arm"]["contacts"][0]["previous_tick_estimate"]["normal_closing_speed_m_s"] = .34
        qualify_first_contact(result)
        self.assertEqual(result["status"], "FAIL")

    def test_latched_receipts_survive_missing_contact_export_tick(self):
        result = self.contact_trace()
        rows = result["instrumented_batches"][0]["payload"]["samples"]
        receipts = {}
        for key, sample in (("first_native_contact_receipt", rows[1]), ("first_force_bearing_contact_receipt", rows[2])):
            receipts[key] = {"observation_physics_tick": sample["tick"], "gripped_at_observation": False,
                "hull_native_at_observation": {"linear_velocity_m_s": [0, 0, -.14]},
                "contacts": sample["mechanics"]["arms"][0]["arm"]["contacts"], "impulse_epsilon_ns": 1e-6}
        result["instrumented_batches"][0]["payload"]["samples"] = [{"tick": 110, "generation": 3,
            "velocity": [0, 0, -.01], "mechanics": {"arms": [{"arm": {"contact_count": 0, "contacts": [], **receipts}}]}}]
        qualify_first_contact(result)
        self.assertEqual(result["status"], "SCRIPT_COMPLETE")
        self.assertEqual(result["first_force_bearing_contact_measurement"]["evidence_source"], "persistent_native_receipt")
        self.assertEqual(result["first_force_bearing_contact_measurement"]["physics_tick"], 101)
        self.assertAlmostEqual(result["first_force_bearing_contact_measurement"]["hull_speed_at_first_report_m_s"], .14)

    def test_clamp_induced_first_impulse_is_not_a_pre_grip_landing(self):
        result = self.contact_trace()
        sample = result["instrumented_batches"][0]["payload"]["samples"][-1]
        arm = sample["mechanics"]["arms"][0]["arm"]
        receipt = {"observation_physics_tick": sample["tick"], "gripped_at_observation": True,
                   "hull_native_at_observation": {"linear_velocity_m_s": [0, 0, -.14]}, "contacts": arm["contacts"]}
        arm["first_native_contact_receipt"] = receipt
        arm["first_force_bearing_contact_receipt"] = receipt
        qualify_first_contact(result)
        self.assertEqual(result["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
