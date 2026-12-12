import math, unittest
from metrics import direction_angle,quaternion_angle,locked_motion,distance
class Controls(unittest.TestCase):
    def test_stationary_cursor(self):self.assertEqual(distance([.5,.2],[.5,.2]),0)
    def test_moving_cursor(self):self.assertEqual(distance([0,0],[3,4]),5)
    def test_camera_stationary_hull_turn(self):
        self.assertAlmostEqual(direction_angle([0,0,-1],[0,0,-1]),0)
        self.assertAlmostEqual(direction_angle([0,0,-1],[1,0,0]),90)
    def test_camera_orbit(self):self.assertAlmostEqual(direction_angle([0,0,-1],[0,0,1]),180)
    def test_quaternion_sign(self):self.assertAlmostEqual(quaternion_angle([0,0,0,1],[0,0,0,-1]),0)
    def test_quaternion_turn(self):self.assertAlmostEqual(quaternion_angle([0,0,0,1],[0,math.sqrt(.5),0,math.sqrt(.5)]),90)
    def test_trusted_locked_motion(self):
        e=[{"type":"mousemove","trusted":True,"locked":False,"ms":1,"dx":9,"dy":8},
           {"type":"mousemove","trusted":True,"locked":True,"ms":2,"dx":3,"dy":4},
           {"type":"mousemove","trusted":False,"locked":True,"ms":3,"dx":90,"dy":90},
           {"type":"mousemove","trusted":True,"locked":True,"ms":4,"dx":2,"dy":-1}]
        self.assertEqual(locked_motion(e,1,4),[5,3])
if __name__=="__main__":unittest.main()
