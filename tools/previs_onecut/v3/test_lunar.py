"""元データの無い環境でも、正規化・カリング・月面の数値ゲートを検査する。"""
import unittest
import numpy as np
from mare import Field,flight
from lunar_dust import Cloud,deformation
from release import lunar_checks
import breccia


class Chips(unittest.TestCase):
    def test_angular_and_closed(self):
        for level in (0,1,2):
            p,t=breccia.split(np.random.default_rng(16),np.ones(500),level)
            k=20*4**level
            self.assertEqual(t.shape,(500*k,3))
            a,b,c=p.reshape(-1,3)[t].transpose(1,0,2)
            self.assertTrue((np.einsum('ij,ij->i',a,np.cross(b-a,c-a))>0.).all())
            edges=t[:k,[[0,1],[1,2],[2,0]]].reshape(-1,2)
            self.assertEqual(sorted(map(tuple,edges)),sorted(map(tuple,edges[:,::-1])))
            self.assertGreater(np.std(np.ptp(p[:,:,2],axis=1)),.105)

    def test_partial_burial(self):
        r=np.random.default_rng(19)
        span=r.uniform(.001,.041,352)
        p,t=breccia.split(r,span,2)
        f=Field.__new__(Field)
        f.a=np.array([-1.,1.])
        f.z=np.array([[0.,.4],[.65,-.15]])
        p=breccia.settle(r,p,f,*r.uniform(-.75,.75,(2,len(p))))
        gap=p[:,:,2]-f.sample(p[:,:,0],p[:,:,1])
        self.assertTrue((gap.min(1)<0.).all())
        self.assertTrue((gap.max(1)>0.).all())


class Relief(unittest.TestCase):
    def test_diagonal(self):
        f=Field.__new__(Field)
        f.a=np.array([-1.,1.])
        f.z=np.array([[0.,1.],[2.,1.]])
        f.settled=f.z+3.
        self.assertAlmostEqual(f.sample(-.5,.5),1.25)
        self.assertAlmostEqual(f.sample(.5,-.5),.75)
        self.assertAlmostEqual(f.sample(.0,.0,True),3.5)

    def test_vacuum(self):
        p=np.array([[1.,2.,0.]])
        v=np.array([[.61,-.87,.81]])
        q,w=flight(p,v,np.array([1.]))
        np.testing.assert_allclose(q,[[1.61,1.13,0.]])
        np.testing.assert_allclose(w,[[.61,-.87,-.81]])

    def test_collision(self):
        f=Field()
        c=Cloud(f,863)
        m=c.metrics()
        self.assertLess(m['first_mm'],.001)
        self.assertLess(m['second_mm'],.001)
        self.assertEqual(m['rest_mm'],0.)
        self.assertLess(m['gravity_error'],.000001)
        self.assertGreater(min(c.first),.012)
        self.assertAlmostEqual(f.sample(0.,0.),0.)
        self.assertEqual(deformation(104.99),0.)
        self.assertAlmostEqual(deformation(120.),1.)
        self.assertFalse(c.state(105.)[3].any())
        positions,v,a,released=c.state(185.)
        self.assertTrue(released.all())
        self.assertTrue((v==0.).all())
        np.testing.assert_allclose(positions,c.rest)
        partial=c.state(111.)[0]
        c.state(123.)
        c.state(105.)
        np.testing.assert_allclose(c.state(111.)[0],partial)


class Gate(unittest.TestCase):
    def setUp(self):
        times=sorted(set(range(241))|{i/4 for i in range(338,543)}|{i/8 for i in range(784,956)})
        self.rows=[dict(frame=n,shaft_z=.18 if n<105 else (0. if n==105 else -.22),
                   leg_margin_px=11 if n<125 else -1,flag=[.41,.63],torso=.85,wrist_mm=.036,
                   edge_mm=.3,grip_mm=[.35]*6) for n in times]
        self.q=dict(verdict='PASS',errors=[],intersections=[],flag_vertices=19931,
                  glove_vertices=1995,shin_vertices=6918,pad_mm=.0,sole=[dict(contact=4)]*2,
                  feet=[['foot',5341,863,-40.,15]]*4,first_boot=125.,samples=len(times),track=self.rows,
                  shadow={n:[dict(xy=[x,y]) for x,y in ((.6,.1),(.6,.21),(.91,.17),(.88,.09))]
                          for n in ('104','105','106','114','123')},
                  rays=dict(azimuths=96,clear_rays=288,seating_min_mm=2.36,
                            forward_x=[.191,.202],back_x=[-.211,-.164]),
                  dust=dict(total=132873,gravity_m_s2=1.62,gravity_error=1e-9,
                            first_mm=.0003,second_mm=.00041,rest_mm=.0,
                            birth=[105.023,110.3],last_impact=159.))
        lunar_checks(self.q)

    def test_reversed(self):
        self.q['rays']['back_x'][1]=.217
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_intrusion(self):
        self.rows[50]['edge_mm']=-.001
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_shadow_cut(self):
        self.q['shadow']['114'][2]['xy'][0]=1.07
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_shadow_edge_on(self):
        self.q['shadow']['105'][1]['xy'][1]=.108
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_first_visible(self):
        self.q['first_boot']=126
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_early_boot(self):
        next(p for p in self.rows if p['frame']==104.875)['leg_margin_px']=-.31
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_stalled(self):
        next(p for p in self.rows if p['frame']==105.25)['shaft_z']=.0
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_missing(self):
        self.rows.pop(205)
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_terrestrial(self):
        self.q['dust']['gravity_m_s2']=9.81
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_pad_not_probe(self):
        self.q['feet'][2]=['probe',39000,1901,-48.,1]
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_shaft_recoil(self):
        row=next(p for p in self.rows if p['frame']==118.25)
        row['shaft_z']+=.0032
        lunar_checks(self.q)
        row['shaft_z']+=.003
        self.assertRaises(ValueError,lunar_checks,self.q)

    def test_anchor(self):
        self.rows[-1]['shaft_z']+=.002
        self.assertRaises(ValueError,lunar_checks,self.q)
