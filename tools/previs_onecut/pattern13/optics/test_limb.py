"""月の海が画面下を抜け、カメラ平面を横切るときの回帰試験。"""
import unittest

from limb import advance, follow, np


class Maria(unittest.TestCase):
    image=np.full((720,1280),82,'u1')
    projection=(np.zeros(3),np.eye(3),np.array([640.,360.]),np.array([100.,-100.]))

    def track(self,*points):
        with np.errstate(all='raise'):
            return follow(self.image,self.projection,np.asarray(points))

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
