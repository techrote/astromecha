import unittest
from render_metrics import MIXED_GAMEPLAY_SCENARIOS, stats, summarize

def sample():
    return {"source":{"commit":"x"},"status":"SCRIPT_COMPLETE","scenario":"render-idle",
            "render_window_start":{"tick":0,"ms":0},"render_window_end":{"tick":60,"ms":1000},
            "render_initial":{"physics_hz":60,"profile":"standard"},"render_browser_drops":0,
            "render_batches":[{"payload":{"drops_total":0,"frames":[[0,0,500,False,1],[500000,30,500,False,1],[1000000,60,500,False,1]]}}]}

class RenderMetricsTests(unittest.TestCase):
    def test_cadence_is_not_physics_rate(self):
        s,_=summarize(sample())
        self.assertTrue(s["measurement_valid"])
        self.assertEqual(s["real_time_ratio"],1)
        self.assertEqual(s["engine_draws_per_wall_s"],2)
        self.assertEqual(s["frame_interval_ms"]["median"],500)
    def test_paused_invalid(self):
        r=sample();r["render_batches"][0]["payload"]["frames"][1][3]=True
        self.assertFalse(summarize(r)[0]["measurement_valid"])
    def test_dropped_invalid(self):
        r=sample();r["render_batches"][0]["payload"]["drops_total"]=1
        self.assertFalse(summarize(r)[0]["measurement_valid"])
    def test_missing_invalid(self):
        r=sample();del r["render_window_end"]
        self.assertFalse(summarize(r)[0]["measurement_valid"])
    def test_percentiles(self):
        self.assertEqual(stats(list(range(1,101)))["p99"],99)
    def test_cumulative_mixed_scope_preserves_strict_performance_scope(self):
        self.assertIn("cumulative-combined", MIXED_GAMEPLAY_SCENARIOS)
        self.assertNotIn("render-idle", MIXED_GAMEPLAY_SCENARIOS)
        r=sample();r["scenario"]="cumulative-combined"
        r["render_batches"][0]["payload"]["frames"][1][3]=True
        r["instrumented_browser_drops"]=0
        r["instrumented_batches"]=[{"payload":{"dropped_total":0,"samples":[
            {"tick":i,"physics_delta_s":1/60} for i in range(61)]}}]
        s,_=summarize(r)
        self.assertFalse(s["measurement_valid"])
        self.assertTrue(s["mixed_gameplay_measurement_valid"])
        self.assertEqual(s["mixed_gameplay_physical_sample_count"],61)
        r["instrumented_batches"][0]["payload"]["dropped_total"]=1
        self.assertFalse(summarize(r)[0]["mixed_gameplay_measurement_valid"])
