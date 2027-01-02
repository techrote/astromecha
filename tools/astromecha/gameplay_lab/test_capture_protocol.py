"""Regression controls for bounded evidence recovery and workflow scalar output."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pilot import capture_observation


class SnapshotHandle:
    def __init__(self, truncate=False, mismatch=False):
        self.arrays={"observation_samples":[{"index":i} for i in range(3)],
                     "observation_events":[],"observation_frames":[{"index":i} for i in range(600)],
                     "highrate_browser_events":None,"highrate_browser_frames":[],
                     "highrate_browser_sync":[],"instrumented_batches":[{"index":i,"payload":{"samples":[{"tick":i}]}} for i in range(17)],
                     "render_batches":[{"index":i,"payload":{"frames":[]}} for i in range(33)]}
        self.calls=[];self.truncate=truncate;self.mismatch=mismatch;self.disposed=False

    def evaluate(self, expression, parameter=None):
        if parameter is None:
            return {"metadata":{"observation_clock":10,"capture_snapshot_browser_ms":20,"capture_state":{"paused":True}},
                    "counts":{k:len(v) if v is not None else None for k,v in self.arrays.items()}}
        self.calls.append(parameter)
        result=self.arrays[parameter["key"]][parameter["start"]:parameter["end"]]
        if self.truncate and parameter["key"]=="instrumented_batches" and parameter["start"]==4:
            result=result[:-1]
        result=copy.deepcopy(result)
        if "JSON.stringify" in expression:
            if self.mismatch and parameter["key"]=="instrumented_batches" and parameter["start"]==0:
                result[0]["index"]=-1
            return json.dumps(result)
        return result

    def dispose(self):
        self.disposed=True


class SnapshotPage:
    def __init__(self, handle):self.handle=handle
    def evaluate_handle(self, expression):return self.handle
    def evaluate(self, expression):return 40


class CaptureProtocolControls(unittest.TestCase):
    def test_large_archive_uses_bounded_slices_and_retains_nulls(self):
        handle=SnapshotHandle();result={"initial_state":{"physics_tick":0},"final_workload_state":{"physics_tick":18}}
        with tempfile.TemporaryDirectory() as folder:
            capture_observation(SnapshotPage(handle),result,Path(folder))
        self.assertEqual(result["observation_capture"]["status"],"COMPLETE")
        self.assertEqual([r["index"] for r in result["instrumented_batches"]],list(range(17)))
        self.assertEqual([r["index"] for r in result["render_batches"]],list(range(33)))
        self.assertEqual(result["observation_capture"]["protocol_equivalence"],{
            "instrumented_batches":{"rows":4,"pass":True},"render_batches":{"rows":16,"pass":True}})
        self.assertEqual(len(result["observation"]["frames"]),600)
        self.assertIsNone(result["highrate_browser_events"])
        self.assertFalse(result["observation_archive_coverage"]["end_bound_covered"])
        self.assertEqual(result["observation_archive_coverage"]["end_ticks_not_covered"],2)
        self.assertIsNone(result["observation_archive_coverage"]["engine_pending_buffer_count"])
        self.assertEqual(result["highrate_browser_frames"],[])
        self.assertTrue(all(c["end"]-c["start"]<=(4 if c["key"]=="instrumented_batches" else 16 if c["key"]=="render_batches" else 256) for c in handle.calls))
        self.assertTrue(handle.disposed)

    def test_json_transport_value_mismatch_fails_before_admitting_rows(self):
        handle=SnapshotHandle(mismatch=True);result={}
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(RuntimeError,"transport changed captured values"):
                capture_observation(SnapshotPage(handle),result,Path(folder))
        self.assertEqual(result["observation_capture"]["status"],"FAILED_OR_PARTIAL")
        self.assertEqual(result["observation_capture"]["counts_received"]["instrumented_batches"],0)
        self.assertEqual(result["instrumented_batches"],[])
        self.assertEqual(len(result["observation"]["frames"]),600)
        self.assertTrue(handle.disposed)

    def test_truncated_transfer_fails_and_keeps_recovered_prefix(self):
        handle=SnapshotHandle(truncate=True);result={}
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(RuntimeError,"chunk length mismatch"):
                capture_observation(SnapshotPage(handle),result,Path(folder))
        self.assertEqual(result["observation_capture"]["status"],"FAILED_OR_PARTIAL")
        self.assertEqual(result["observation_capture"]["counts_received"]["instrumented_batches"],4)
        self.assertEqual(len(result["observation"]["frames"]),600)
        self.assertTrue(handle.disposed)

    def test_workflow_scalars_are_plain_and_matrices_are_json(self):
        script=Path(__file__).with_name("characterisation_plan.py")
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/"outputs"
            env={**os.environ,"GITHUB_SHA":"a"*40,"GITHUB_RUN_ID":"123","GITHUB_OUTPUT":str(output)}
            subprocess.run([sys.executable,str(script)],env=env,check=True,capture_output=True,text=True)
            values=dict(line.split("=",1) for line in output.read_text().splitlines())
        self.assertRegex(values["candidate_source"],r"^[0-9a-f]{40}$")
        self.assertIn(values["overhead_scenario"],("overhead","overhead_idle"))
        self.assertIn(values["overhead"],("true","false"))
        self.assertIn("include",json.loads(values["gameplay"]))
        self.assertIn("include",json.loads(values["exports"]))


if __name__=="__main__":unittest.main()
