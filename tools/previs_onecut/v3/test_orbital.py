"""Scene 7の誤った合格を、撮影原画がない環境でも検出する。"""
from math import cos,sin
import unittest
from orbital_motion import frames,validate,bounds,light_history
from optical_diff import compare,region
import numpy as np


class Lighting(unittest.TestCase):
    @staticmethod
    def log(n,counts):
        out=[]
        for c in counts:
            out.append(f'Number of lights sent to the device: {c}')
            out.append(f'Use light tree with {c} emitters')
        return [*out,"FRAME_DONE {'frame': %d, 'sha256': '%s'}"%(n,'a'*64)]

    def test_start(self):
        rows=self.log(109,[1])+self.log(110,[1,11])+self.log(156,[11])
        self.assertEqual(list(light_history(rows)),[109,110,156])

    def test_jet(self):
        self.assertRaises(ValueError,light_history,self.log(161,[8]))

    def test_missing_or_extra_layer(self):
        self.assertRaises(ValueError,light_history,self.log(130,[11]))
        self.assertRaises(ValueError,light_history,self.log(156,[1,11]))

    def test_emitters(self):
        self.assertRaises(ValueError,light_history,self.log(199,[14])[::2])

    def test_sign(self):
        a=np.zeros((32,32,3),dtype='uint8')
        b=a.copy()
        b[8:16,8:16]=255
        q=compare(a,b,[8,8,24,16])
        self.assertAlmostEqual(q['dark8'],-255.)
        self.assertEqual(q['changed'],64)
        self.assertRaises(ValueError,compare,a,b,[-1,8,24,16])

    def test_projection(self):
        src={'reflections':[{'frame':148,'panel':[[.5,.5],[.75,.75]]}]}
        self.assertEqual(region('panel',148,src),[623,343,978,558])


class Orbit(unittest.TestCase):
    def setUp(self):
        self.camera=[dict(frame=n,lens_mm=40.,exposure_ev=-.3,position_m=[n,0.,0.],pan_deg_s=10.)
                     for n in range(1,601)]
        self.rows={}
        for n in frames():
            a=min(n*.009,.84)
            self.rows[n]=dict(frame=n,normal=1.,up=.987,axis=[cos(a),sin(a),0.],shells=.0,head_deg_s=21.,
                              actuator_mm=.04,front_cos=.86,hull_m=.213,silica_m=.167,
                              obstruction=False,through_window=True,role=.79,
                              center_hit_m=.58+abs(n-138.)*.014,focus_offset_mm=33.,
                              visor_xy=[.5,.502],visor_span=.61,lens=40.,exposure=-.3,
                              depth_reserve_m=12300.,bells=[[.14,.7]]*3,
                              nose=[.21,.613],tail=[.14,.7],disk=.94,planet_xy=[.5,.5])
        bones=dict(total=65,error=.0)
        entry=dict(bones=bones,bodies=dict(total=11,error=0.),geometry=True,sky=True,
                   rays=dict(clear_rays=288,azimuths=96,seating_min_mm=2.96,forward_x=[.19],back_x=[-.16,-.14]))
        fixed=dict(body_vertices=26643,gloves={k:dict(vertices=1463,overlap=0,gap_mm=.27) for k in ['Left','Right']},
                   penetration={'seat':0},screen_gap_mm=[.521,.54],bores=[.0]*3,
                   mount={k:[120,22] for k in ('fwd_R','fwd_L','aft_R','aft_L')})
        self.q=dict(rows=list(self.rows.values()),samples=len(self.rows),entry=entry,rigid=fixed,
                    reflections=[dict(frame=n,tested=1200,rails=3,panel=[[.6,.7]]*22)
                                 for n in [133,148,161,175,180,192]])
        self.assertEqual(self.check(),'PASS')

    def check(self):
        return validate(self.q,self.camera)['verdict']

    def test_subframe(self):
        self.rows[137.125]['obstruction']=True
        self.assertEqual(self.check(),'FAIL')

    def test_moon(self):
        self.q['entry']['bones']['total']=64
        self.assertEqual(self.check(),'FAIL')

    def test_helmet(self):
        self.rows[128]['front_cos']=-.8
        self.assertEqual(self.check(),'FAIL')

    def test_glass(self):
        self.rows[146.5]['silica_m']=.01
        self.assertEqual(self.check(),'FAIL')

    def test_short_approach(self):
        self.rows[138]['center_hit_m']=.368
        self.assertEqual(self.check(),'FAIL')

    def test_no_view(self):
        self.q['reflections'][1]['panel']=[]
        self.assertEqual(self.check(),'FAIL')

    def test_contact(self):
        self.q['rigid']['gloves']['Left']['gap_mm']=3.
        self.assertEqual(self.check(),'FAIL')

    def test_wing(self):
        self.q['rigid']['mount']['aft_L']=[121,0]
        self.assertEqual(self.check(),'FAIL')

    def test_stop(self):
        self.camera[559]['position_m']=self.camera[558]['position_m']
        self.assertEqual(self.check(),'FAIL')

    def test_limb(self):
        left,right,top,bottom=bounds(self.rows[500])
        self.assertAlmostEqual(bottom-top,.94)
        self.assertAlmostEqual(right-left,.94*9./16)
        self.assertLess(bounds(self.rows[500],True)[2],top)
        for row in self.rows.values():
            row['planet_xy']=[.51,.389]
        self.assertEqual(self.check(),'FAIL')

    def test_missing(self):
        self.q['rows'].pop(367)
        self.assertRaises(ValueError,self.check)

    def test_nan(self):
        self.rows[12]['up']=float('nan')
        self.assertRaises(ValueError,self.check)


if __name__=='__main__':
    unittest.main()
