import unittest
from math import sin,cos,pi

from acting_report import actors,contact_starts
from run import dimensions
from grass_compare import compare
from compare_skin import enforce
from wrist_check import deviation


class ActingTests(unittest.TestCase):
    def test_terminal_camera_pickup(self):
        import copy
        import numpy as np
        from exit_pickup import compare_track
        old=[dict(frame=f,camera_world=np.eye(4).tolist(),pose=[1,2,3])
             for f in (1.,717.,717.25,717.5,717.75,718.,718.25)]
        new=copy.deepcopy(old)
        new[-1]['camera_world'][1][3]=.03
        self.assertEqual(compare_track(old,new),3)
        for i,k in ((0,'camera_world'),(2,'camera_world'),(5,'camera_world'),(6,'pose')):
            changed=copy.deepcopy(new)
            changed[i][k]=np.zeros((4,4)).tolist()
            with self.assertRaises(ValueError):
                compare_track(old,changed)

    def test_exit_endpoints(self):
        import numpy as np
        from rail import check
        from run_exit import measure
        positions={}
        for f in (717.,717.25,717.5,717.75,718.,718.25):
            m=np.eye(4)
            m[1,3]=.14*(f-718)
            positions[f]=dict(camera_world=m.tolist(),lens_mm=25.,focus_m=13.,exposure_ev=0.)
        self.assertEqual(check(positions)['verdict'],'PASS')
        positions[718.25]=positions[718]
        self.assertEqual(check(positions)['verdict'],'FAIL')
        probes=[dict(tip=[f,f*f,2.]) for f in (-1.,0.,1.)]
        self.assertEqual(measure(*probes,.5)['tip']['velocity_m_s'],[2.,0.,0.])
        with self.assertRaises(ValueError):
            measure(*probes[:2],{},.5)

    def test_shaft_profile(self):
        import numpy as np
        from shaft_contrast import profile
        a,b=np.array([5.,22.]),np.array([63.,22.])
        tile=np.full((45,72),120,dtype=np.uint8)
        self.assertEqual(profile(tile,a,b)['mid'],0)
        for color in (30,210):
            tile[21:24]=color
            row=profile(tile,a,b)
            self.assertAlmostEqual(row['mid'],90)
            self.assertEqual(row['distinct_fraction'],1)

    def test_perspective_sampling(self):
        from screen_acting import measure
        import numpy as np
        actor=dict(name='A',cycles=[dict(first=660,last=675,foot='L')])
        rows=[]
        for f in range(658,719):
            x=f-658
            body=dict(bones=dict(Head=[x,1,-10],Pelvis=[x,0,-10]),
                      spear_tip=[x-1,(f%5)/10,-10],spear_butt=[x+1,0,-10],
                      grips=[dict(center=[x,.5,-10],side='L')])
            rows.append(dict(frame=f,hunters=[body],camera_world=np.eye(4),lens_mm=36,sensor_mm=36))
        for fps,n in ((15,30),(30,61)):
            result=measure(rows,actor,0,fps)
            self.assertEqual(len(result['samples']),n)
            self.assertEqual(result['range_by_cycle']['hand_x_px'],[0,0])
            self.assertAlmostEqual(result['range_by_cycle']['tip_y_px'][0],51.2)
            with self.assertRaises(ValueError):
                measure(rows[2:],actor,0,fps)

    def test_wrist_direction(self):
        self.assertAlmostEqual(deviation([0,0,0],[0,.23,0],[0,.31,0]),0.)
        self.assertAlmostEqual(deviation([0,0,0],[0,.23,0],[.1,.23,0]),90.)
        with self.assertRaises(ValueError):
            deviation([0,0,0],[0,0,0],[0,.1,0])

    def test_skin_limits(self):
        motion=dict(hip_cm=[8.,12.],head_cm=[8.,12.],pitch_deg=[8.,14.],
                    pelvis_deg=[10.,20.],shoulder_deg=[8.,12.],grip_cm=[12.,20.],
                    counter=[-.99,-.85])
        enforce('A',0,motion)
        for i in (1,2):
            enforce('BC'[i-1],i,{**motion,'pitch_deg':[10.,15.]})
            with self.assertRaises(ValueError):
                enforce('BC'[i-1],i,motion)
        for k,bad in [('hip_cm',[6.,9.]),('pitch_deg',[7.9,11.]),
                      ('grip_cm',[11.,18.]),('counter',[-.91,.3])]:
            with self.assertRaises(ValueError):
                enforce('A',0,{**motion,k:bad})

    def test_field_lighting(self):
        ref=dict(bands=[122.,89.,71.],contrast=[35.,24.,18.])
        self.assertTrue(compare(ref,ref)['ok'])
        self.assertFalse(compare(ref,{**ref,'bands':[122.,120.,84.]})['ok'])
        self.assertFalse(compare(ref,{**ref,'contrast':[35.,24.,6.]})['ok'])

    def test_dimensions(self):
        self.assertEqual(dimensions('final'),(1280,720))
        self.assertEqual(dimensions('final','1440'),(2560,1440))
        self.assertEqual(dimensions('preview'),(854,480))
        with self.assertRaises(ValueError):
            dimensions('preview','1440')

    def stride(self):
        rows=[]
        for i in range(-8,316):
            t=i/4
            phase=pi*t/7
            rise=-cos(2*pi*(t-1.5)/7)
            rows.append(dict(frame=640+t,support_center=641+7*(t//7),
                             gap_mm=2.5 if t%7<=2 else 55,foot='LR'[int(t//7)%2],
                             angle_deg=22+5.5*rise,grip_cm=40+7*sin(phase),
                             grip_up_cm=110+5*rise,tip_cm=145+12*rise,
                             head_cm=145+5*rise,hip_cm=85+5*rise,
                             head_world_cm=-2255+5*rise,hip_world_cm=-2315+5*rise,
                             pelvis_deg=9*sin(phase),shoulders_deg=-7*sin(phase),
                             lean_deg=25+2*rise))
        return rows

    def test_actual_contact(self):
        rows=self.stride()
        rows[2]['gap_mm']=1.
        starts=list(contact_starts(rows))
        self.assertEqual(starts[0]['frame'],640.)
        self.assertEqual(starts[1]['frame'],647.)
        errors=[]
        d=actors(rows,0,errors)
        self.assertFalse(errors)
        self.assertEqual(d['cycle_spans']['angle_deg'],[11,11])
        self.assertEqual(d['step_spans']['hip_cm'],[10,10])

    def test_single_frozen_cycle_rejected(self):
        for key in ('head_cm','hip_cm','grip_cm','angle_deg','lean_deg','tip_cm'):
            data=self.stride()
            for s in data:
                if 654<=s['frame']<=668:
                    s[key]=.01
            errors=[]
            actors(data,0,errors)
            self.assertTrue(errors,key)

    def test_wrong_counter_and_missing_sample(self):
        rows=self.stride()
        for s in rows:
            s['shoulders_deg']*=-1
        errors=[]
        actors(rows,0,errors)
        self.assertTrue(errors)
        del rows[71]
        with self.assertRaises(RuntimeError):
            actors(rows,0,[])
