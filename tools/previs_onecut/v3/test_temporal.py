"""Blender同梱Pythonでカメラ接続と点滅検出を検証。"""
import unittest
import numpy as np
from boundary import step
from temporal import characterize


def pose(x, angle):
    u, v = np.cos(angle), np.sin(angle)
    matrix = [[u,-v,0,x],[v,u,0,0],[0,0,1,0],[0,0,0,1]]
    return dict(camera_world=matrix, lens_mm=35+x, focus_m=3+x, exposure_ev=x)


class TemporalTest(unittest.TestCase):
    def test_small_angle(self):
        row = step(pose(25,0),pose(24,-1e-8),1/30)
        np.testing.assert_allclose(row['spin_rad_s'],[0,0,-3e-7])
        np.testing.assert_allclose(row['velocity_m_s'],[-30,0,0])
        self.assertAlmostEqual(row['ev_s'],-30)
        self.assertAlmostEqual(row['lens_mm_s'],-30)

    def test_wrap(self):
        row = step(pose(0,np.pi-.03),pose(0,-np.pi+.04),1/30)
        np.testing.assert_allclose(row['spin_rad_s'],[0,0,2.1])

    def test_local_and_wide(self):
        v = np.ones((60,9,16))*75
        v[11,6,2] = 5
        v[35] += 11
        r = characterize(v, np.arange(1,121,2), np.ones(59))
        self.assertEqual(r['local_flash'][0]['frame'],23)
        self.assertEqual(r['local_flash'][0]['tile_xy'],[2,6])
        self.assertEqual(r['whole_flash'][0]['frame'],71)
        self.assertEqual(r['whole_flash'][0]['value'],11)

    def test_steady_fade(self):
        v = np.arange(90).reshape(-1,1,1)*np.ones((90,9,16))
        change = np.ones(89)
        change[47] = 0
        r = characterize(v,np.arange(1,91),change)
        self.assertEqual(r['local_flash'][0]['value'],0)
        self.assertEqual(r['slowdown'][0]['frame'],49)


if __name__ == '__main__':
    unittest.main()
