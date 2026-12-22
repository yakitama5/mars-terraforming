"""有限な台形の境界で波や水平線が切れないことの回帰検査。"""
import unittest
import numpy as np
import ocean_edge as sea


class Offshore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        x,y=np.meshgrid(np.linspace(-1.,1.,sea.NX),np.linspace(0.,1.,sea.NY))
        cls.inner=np.stack([x*(950.+3600.*y*y),-160.+420.*y+6200.*y**2.35,
                           np.sin(x+4.*y)],axis=-1).reshape(-1,3).astype('f')
        cls.co,cls.quads,cls.factor,cls.sag,cls.shore=sea.deep_water(cls.inner)

    def test_shared_edge(self):
        ring=sea.border()
        self.assertEqual(len(set(ring)),2*(sea.NX+sea.NY)-4)
        first=self.quads[:len(ring)]
        np.testing.assert_array_equal(first[:,0],ring)
        np.testing.assert_array_equal(first[:,3],np.roll(ring,-1))
        np.testing.assert_array_equal(self.co[:sea.INNER],self.inner)
        np.testing.assert_array_equal(self.factor[:sea.INNER],1.)
        np.testing.assert_array_equal(self.sag[:sea.INNER],0.)
        self.assertGreater(self.shore[0].min(),.998)
        self.assertEqual(self.shore[-1].max(),0.)

    def test_normals(self):
        a,b,c,d=self.co[self.quads].transpose((1,0,2))
        self.assertTrue((np.cross(b-a,c-a)[:,2]>0).all())
        self.assertTrue((np.cross(c-a,d-a)[:,2]>0).all())

    def test_sphere(self):
        far=self.sag< -30.
        verts=self.co[far].astype(float)
        verts[:,2]=self.sag[far]+float(sea.RADIUS)
        self.assertLess(np.max(abs(np.linalg.norm(verts,axis=1)-sea.RADIUS)),.5)
        self.assertFalse(np.any(self.factor[far]))

    def test_horizon(self):
        mesh=self.co.copy()
        mesh[:,2]=mesh[:,2]*self.factor+self.sag
        view=np.eye(4)
        view[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]
        view[:3,3]=[-24.,-254.,65.]
        report=sea.audit(view,36.,mesh,350000.,1.)
        self.assertAlmostEqual(report['distance_m'],32911.,delta=2.)
        self.assertLess(report['error_px'],.01)
        self.assertRaises(ValueError,sea.audit,view,36.,mesh,10000.,1.)
        self.assertRaises(ValueError,sea.audit,view,36.,self.co,350000.,1.)
