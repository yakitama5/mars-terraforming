"""波の位相、鏡面の法線、露光内速度を任意の再開位置で検証。"""
import unittest
import numpy as np
from swell import seconds,spectrum,Ocean


class TestSwell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid=Ocean(nx=780,ny=660)

    def test_time(self):
        self.assertAlmostEqual(seconds(420),23./3.)
        self.assertAlmostEqual(seconds(421),7.7)
        self.assertAlmostEqual(seconds(421)-seconds(419),1./15.)
        self.assertAlmostEqual(seconds(421)-seconds(420),1./30.)

    def test_no_backface(self):
        for n in (289,367,419,420,421,470,633):
            prof=self.grid.profile(seconds(n))
            self.assertEqual(prof['inverted'],0)
            self.assertGreater(prof['min_jacobian'],.2)
            self.assertGreater(prof['significant_height_m'],.64)
            self.assertGreater(prof['peak_slope_deg'],12.)
            self.assertGreater(prof['foam'],.002)
            self.assertLess(prof['foam'],.25)

    def test_velocity(self):
        t=seconds(420)
        mesh,speed,foam,jac=self.grid.solve(t)
        before=self.grid.solve(t-.25/30)[0]
        after=self.grid.solve(t+.25/30)[0]
        near=self.grid.y<100.
        difference=np.abs((after-before)[near]*60.-speed[near])
        self.assertLess(np.quantile(difference,.999),.004)
        self.assertLess(np.max(np.abs((after-mesh-speed/120.)[near])),.0015)
        self.assertGreater(np.ptp(mesh[:,:,2]),1.)

    def test_stateless(self):
        a=self.grid.solve(seconds(421))
        self.grid.solve(seconds(310))
        b=Ocean(nx=780,ny=660).solve(seconds(421))
        self.assertEqual(len(list(spectrum())),33)
        for x,y in zip(a,b,strict=True):
            np.testing.assert_array_equal(x,y)
        self.assertTrue((a[2]>=0).all())
        self.assertTrue((a[2]<=1.).all())
