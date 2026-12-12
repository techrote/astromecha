"""Scientific positive controls for the new characterisation summaries."""
import unittest

from characterise import characterise
from compare_characterisation import interpolate


class CharacterisationControls(unittest.TestCase):
    def test_missing_receipt_projection_does_not_become_hit_error(self):
        run={"scenario":"control","status":"SCRIPT_COMPLETE","instrumented_batches":[{"payload":{
            "shots":[{"hit":True,"projected_impact":[20,20],"aim_screen":[10,10]}]}}]}
        report,_=characterise(run)
        self.assertEqual(report["aim"]["physical_hit_receipts"],1)
        self.assertEqual(report["aim"]["completed_hit_cursor_error_px"]["n"],0)

    def test_real_receipt_projection_and_miss_classified_separately(self):
        run={"scenario":"control","status":"SCRIPT_COMPLETE","instrumented_batches":[{"payload":{
            "shots":[{"hit":True,"completed_impact_projected":[13,14],"aim_screen":[10,10]},
                     {"hit":False,"completed_impact_projected":[10,10],"aim_screen":[10,10]}]}}]}
        report,_=characterise(run)
        self.assertEqual(report["aim"]["completed_hit_cursor_error_px"]["median"],5)
        self.assertEqual(report["aim"]["physical_hit_fraction_of_admitted_shots"],.5)

    def test_ordinary_mouse_known_coupling_is_detected(self):
        def state(tick, rotation, angle):
            import math
            return {"tick":tick,"hull_quaternion":[0,math.sin(angle/2),0,math.cos(angle/2)],
                    "camera_quaternion":[0,0,0,1],"requested_rotation":[0,rotation,0],
                    "aim_limited":True}
        a,b=state(10,0,0),state(20,.5,.3)
        run={"scenario":"control","status":"SCRIPT_COMPLETE","checkpoints":[
            {"name":"manual-before","state":{"physics_tick":10,"aim_cursor":[0,0]},"instrumented":a},
            {"name":"manual-after","state":{"physics_tick":20,"aim_cursor":[1,0]},"instrumented":b}],
            "instrumented_batches":[{"payload":{"samples":[a,b]}}]}
        report,_=characterise(run)
        row=report["independent_mouse_windows"][0]
        self.assertEqual(row["requested_rotation_magnitude"]["max"],.5)
        self.assertGreater(row["hull_orientation_change_deg"],17)
        self.assertEqual(row["camera_orientation_change_deg"],0)

    def test_visible_timecode_known_offset(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV optional for pure numerical controls")
        import tempfile
        from pathlib import Path
        from characterise import inspect_video
        layout={"right":8,"bottom":8,"width":304,"height":48,"binary_x":7,"binary_y":24,"bit_pitch":18,"bit_width":14,"bit_height":17}
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"synthetic.avi"
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*"MJPG"),20,(640,360))
            self.assertTrue(writer.isOpened())
            rows=[]
            for i in range(80):
                code=50+i//2
                image=np.zeros((360,640,3),dtype=np.uint8)
                for bit in range(16):
                    x=640-8-304+7+18*bit;y=360-8-48+24
                    image[y:y+17,x:x+14]=255 if code&(1<<bit) else 22
                writer.write(image)
                if i%2==0:rows.append({"code":code,"browser_ms":5000+i*50,"layout":layout})
            writer.release()
            result=inspect_video(path,{"highrate_browser_sync":rows},Path(directory))
            self.assertEqual(result["sync"]["status"],"VALIDATED_VISIBLE_CODES")
            self.assertGreaterEqual(result["sync"]["distinct_codes"],39)
            self.assertLess(abs(result["sync"]["browser_s_minus_video_s"]-5),.06)
            self.assertEqual(result["optical_flow"]["status"],"INSUFFICIENT_FEATURES")

    def test_known_mouse_camera_coupling_is_detected_without_hull_command(self):
        import math
        a={"tick":10,"hull_quaternion":[0,0,0,1],"camera_quaternion":[0,0,0,1],"requested_rotation":[0,0,0],"aim_limited":True}
        b={**a,"tick":20,"camera_quaternion":[0,math.sin(.15),0,math.cos(.15)]}
        run={"scenario":"control","status":"SCRIPT_COMPLETE","checkpoints":[
            {"name":"manual-before","state":{"physics_tick":10,"aim_cursor":[0,0]},"instrumented":a},
            {"name":"manual-after","state":{"physics_tick":20,"aim_cursor":[1,0]},"instrumented":b}],
            "instrumented_batches":[{"payload":{"samples":[a,b]}}]}
        row=characterise(run)[0]["independent_mouse_windows"][0]
        self.assertEqual(row["requested_rotation_magnitude"]["max"],0)
        self.assertEqual(row["hull_orientation_change_deg"],0)
        self.assertGreater(row["camera_orientation_change_deg"],17)

    def test_simulation_video_mapping_interpolates_irregular_pacing(self):
        self.assertEqual(interpolate([(0,10),(1,12),(2,20)],1.5),16)
        self.assertEqual(interpolate([(0,10),(1,12)],-1),10)


if __name__=="__main__":
    unittest.main()
