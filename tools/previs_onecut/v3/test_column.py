import math
import unittest
import column_math as cm
from contact_audit import events


class ColumnTests(unittest.TestCase):
    def test_hard_caps(self):
        args=[35,15,0,0,.2,0,False,0,1]
        self.assertFalse(cm.violations(*args))
        for i,value in enumerate([35.000001,-15.000001,.015,.03,.20001]):
            a=list(args)
            a[i]=value
            self.assertTrue(cm.violations(*a))
            a[i]=math.nan
            self.assertTrue(cm.violations(*a))
        for i,value in ((4,-.02),(5,.29),(7,.1),(8,-1)):
            a=list(args)
            a[6]=True
            a[4]=0.
            a[i]=value
            self.assertTrue(cm.violations(*a))

    def test_stroke(self):
        for k in range(1000):
            count=0
            for i in range(4):
                t=(k/1000-i*.25)%1
                x,h,toe,b=cm.phase_pose(i,t)
                count+=t<=cm.DUTY[i]
                if t<=cm.DUTY[i]:
                    self.assertEqual((h,toe),(0.,0.))
                    self.assertAlmostEqual(cm.phase_pose(i,0)[0],x+cm.STEP*t)
                self.assertLessEqual(h,.20)
                lengths=(.775,.821,.396) if i%2 else (1.196,.846,.516)
                pose=cm.solve(*lengths,x,b,toe)
                self.assertLessEqual(abs(math.degrees(pose.bend)),35)
                self.assertLessEqual(abs(math.degrees(pose.wrist)),15)
                self.assertAlmostEqual(pose.upper+pose.bend+pose.wrist,toe)
                self.assertAlmostEqual(pose.run,x)
                self.assertGreater(pose.drop,1.75)
            self.assertIn(count,(1,2))

    def test_infeasible(self):
        for x in (1.,.43):
            with self.assertRaises(ValueError):
                cm.solve(.215,.16,.083,x,.35,0)

    def test_soil_release(self):
        # 接地予定外であっても、実際に足底がまだ2.5mmの圧縮域内ならずれを許さない。
        for index in (0,1):
            stride=cm.STEP
            anchor=cm.phase_pose(index,0)[0]
            for k in range(20001):
                t=k/20000
                x,lift,toe,_=cm.phase_pose(index,t)
                if lift*(1.99 if index else 2.55)<=.0026:
                    self.assertAlmostEqual(toe,0.,places=7)
                    self.assertAlmostEqual(x+(t-round(t))*stride,anchor,places=7)

    def test_actual_support_overrides_phase(self):
        # 前の撮影で起きた「予定上は遊脚だがまだ接地しながら4.4cm前進」を再現。
        rows=[]
        for index,(height,x) in enumerate(((.01,0.),(-.002,0.),(-.001,.044),(.01,.09))):
            leg=dict(ground_m=height,support=index==1,center=[x,0.,0.],tilt_deg=0.,
                     joint_world=[[0.,0.,2.]])
            rows.append(dict(frame=500+index/4,legs=[leg]))
        impact,=events(rows,0)
        self.assertEqual(impact['samples'],2)
        self.assertAlmostEqual(impact['center_range_mm'],44.)
