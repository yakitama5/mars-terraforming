"""月の海が画面下を抜け、カメラ平面を横切るときの回帰試験。"""
import unittest

from limb import advance, follow, np


class Maria(unittest.TestCase):
    image=np.full((720,1280),82,'u1')
    projection=(np.zeros(3),np.eye(3),np.array([640.,360.]),np.array([100.,-100.]))

    def track(self,*points):
        with np.errstate(all='raise'):
            return follow(self.image,self.projection,np.asarray(points))

    def test_descent_speed(self):
        from optics.review import approach_speed
        def flight(values):
            return {g:dict(horizon_px=[0.,y,395.])
                    for g,y in enumerate(values,2322)}
        actual=flight((25.,55.,81.,105.,140.,191.,235.,271.,300.,314.,318.))
        self.assertEqual(approach_speed(actual)['peak_px'],[51.,2327])
        for values in [(50,61,56,55,73,145,260,312,313,306,303),
                       (50,71,95,117,122,175,214,259,295,315,317),
                       (50,71,95,99,94,97,100,105,110,115,120)]:
            self.assertRaises(ValueError,approach_speed,flight(values))
        del actual[2328]
        self.assertRaises(ValueError,approach_speed,actual)

    def test_night_limb(self):
        from optics.night import compare,regions
        field=np.full((144,256),27,'f')
        night=np.repeat(field.astype('u1')[:,:,None],3,axis=2)
        zones=regions(field.shape,(128.,72.,64.))
        self.assertFalse(zones['shade'][72,128])
        self.assertTrue(zones['shade'][72,88])
        self.assertTrue(zones['limb'][72,64])
        self.assertFalse(zones['limb'][72,192])
        # 明るい側の地形は夜側の評価に入らない。
        night[48:96,147:217,:]=0
        ok=compare(night,field,zones)
        for area in ok.values():
            self.assertEqual(area['below'],0)
        # 左端の影が雲を消すと、円板側と月縁の双方で負になる。
        night[48:96,49:102,:]=15
        bad=compare(night,field,zones)
        for area in bad.values():
            self.assertGreater(area['below'],1000)
            self.assertAlmostEqual(area['minimum'],-12.,places=4)

    def test_rim_projection(self):
        from optics.review import framing,R
        pose=np.eye(4)
        pose[:3,3]=(120.1,-77.1,R+50.)
        def sample(focal,shift=(0.,0.)):
            return framing(dict(exposure=dict(matrix=pose,shift=shift,sensor=36.,focal=focal)))['foreground']
        front=sample(36.)
        zoom=sample(72.)
        moved=sample(36.,(.25,-.125))
        self.assertEqual(front['on_screen_samples'],240)
        self.assertLess(zoom['on_screen_samples'],240)
        np.testing.assert_allclose(zoom['size_px'],2.*np.asarray(front['size_px']),atol=.002)
        np.testing.assert_allclose(moved['bounds_px'],np.asarray(front['bounds_px'])+(-320.,-160.),atol=.002)
        pose[2,3]=R-30.
        with self.assertRaises(ValueError):
            sample(36.)

    def test_clear(self):
        dawn,d=self.track((0.,-1.,-1.),(0.,-2.,-1.),(0.,-3.,-1.))
        self.assertEqual((dawn['points'],dawn['grey'],dawn['median_y']),(3,82.,560))
        edge,e=self.track((0.,-4.,-1.),(0.,-5.,-1.),(0.,-6.,-1.))
        advance(2320,edge,e,d)
        passed,f=self.track((0.,-4.,0.),(0.,-4.,1.),(0.,-6.,-.5))
        advance(2321,passed,f,e)
        self.assertEqual((passed['points'],passed['behind'],passed['median_y']),(0,2,1560))
        self.assertIsNone(passed['grey'])
        gone,g=self.track((0.,-4.,2.),(0.,-4.,3.),(0.,-7.,0.))
        advance(2321,gone,g,f)
        self.assertIsNone(gone['median_y'])

    def test_wrong_exit(self):
        for p in ((0.,-4.,1.),(0.,-2.,-1.),(13.,-1.,-1.)):
            with self.subTest(p=p),self.assertRaises(ValueError):
                advance(2320,*self.track(p),None)
        with self.assertRaises(ValueError):
            self.track((0.,1.,1.))

    def test_single_reversal(self):
        _,last=self.track((0.,-5.,-1.),(0.,-4.,-1.),(0.,-4.,-1.))
        with self.assertRaises(ValueError):
            advance(2321,*self.track((0.,-4.8,-1.),(0.,-8.,-1.),(0.,-9.,-1.)),last)


if __name__=='__main__':
    unittest.main()
