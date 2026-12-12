import math
import unittest

from highrate_analysis import cadence, clock_model, engine_input_latency, quaternion_velocity


class ScientificControls(unittest.TestCase):
    def test_clock_bracket_contains_known_offset(self):
        offset=431.75
        pairs=[{"engine_before_us":us,"engine_after_us":us+400,
                "browser_ms":us/1000+offset+.1} for us in (1000000,2000000,3000000)]
        result=clock_model(pairs)
        lo,hi=result["constant_offset_intersection_ms"]
        self.assertLessEqual(lo,offset);self.assertGreaterEqual(hi,offset)
        self.assertAlmostEqual(result["call_bracket_width_ms"]["max"],.4)

    def test_drift_is_not_hidden_by_constant_clock_fit(self):
        pairs=[{"engine_before_us":0,"engine_after_us":10,"browser_ms":10},
               {"engine_before_us":1000000,"engine_after_us":1000010,"browser_ms":1011}]
        self.assertIsNone(clock_model(pairs)["constant_offset_intersection_ms"])

    def test_known_roll_is_visible_and_quaternion_sign_is_irrelevant(self):
        angle=.2
        q=[0,0,math.sin(angle/2),math.cos(angle/2)]
        w=quaternion_velocity([0,0,0,1],q,.1)
        self.assertAlmostEqual(w[2],2)
        negative=quaternion_velocity([0,0,0,-1],[-x for x in q],.1)
        for a,b in zip(w,negative):self.assertAlmostEqual(a,b)

    def test_cadence_distinguishes_slow_wall_clock_from_physics_ticks(self):
        data=[{"tick":i,"engine_us":i*50000,"simulation_s":i/60} for i in range(10)]
        self.assertAlmostEqual(cadence(data,"engine_us",1e-6)["achieved_hz_over_span"],20)
        self.assertAlmostEqual(cadence(data,"simulation_s")["achieved_hz_over_span"],60)

    def test_coalesced_events_do_not_become_precise_individual_latencies(self):
        renders=[{"engine_us":100000,"aim_screen":[10,10]},
                 {"engine_us":140000,"aim_screen":[20,12],"render_frame":2}]
        events=[{"class":"InputEventMouseMotion","engine_us":110000,"relative":[3,1]},
                {"class":"InputEventMouseMotion","engine_us":120000,"relative":[7,1]}]
        report=engine_input_latency(renders,events)
        self.assertEqual(report["intervals"],1)
        self.assertEqual(report["events"][0]["coalesced_motion_events"],2)
        self.assertEqual(report["events"][0]["first_event_to_render_ms"],30)
        self.assertEqual(report["events"][0]["last_event_to_render_ms"],20)


if __name__=="__main__":unittest.main()
