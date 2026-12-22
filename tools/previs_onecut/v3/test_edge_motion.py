import unittest
import numpy as np
from edge_motion import measure,field


class Tracking(unittest.TestCase):
    def test_shift(self):
        a=np.random.default_rng(29).normal(100.,20.,(180,320)).astype('f')
        b=np.roll(a,(3,-4),axis=(0,1))*1.07+6.
        d=field(a,b)
        self.assertGreaterEqual(d['valid'],40)
        np.testing.assert_allclose(d['median_vector'],[-4,3],atol=.02)
        self.assertAlmostEqual(d['median_speed'],5.,places=2)

    def test_sheet_of_light(self):
        a=np.full((16,180,320),50,dtype='f')
        a[8:,90:]=150
        d=measure(a)
        self.assertEqual(d['pairs'][7]['median_speed'],None)
        self.assertEqual(d['zones']['foreground']['seam_change'],[100,100,100])
        self.assertEqual(d['zones']['sky']['seam_change'],[0,0,0])
        self.assertEqual(d['zones']['all']['seam_change'][0],50)
        with self.assertRaises(ValueError):
            measure(a[:-1])
