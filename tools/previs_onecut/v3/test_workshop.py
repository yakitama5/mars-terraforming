"""検査済みの記録に混入した欠測や違反が再開条件を通らないこと。"""
import unittest
import tempfile
from pathlib import Path
import math
import numpy as np
from release import workshop_checks
from workshop_motion import visual,rotation,framing
from eye_track import sample
from run import retain_order


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        values={k:[[.08,0],[.25,1]] for k in (
            'chin','L_hand','R_hand','L_arm','R_arm','tip','Index','Mid','Thumb','press','lateral')}
        values.update(thumb_intersections=[[0,0],[0,191]],line=[[0.,270],[158.2,307.5]])
        self.room=dict(verdict='PASS',samples=3953,mesh_vertices=111079,distances_mm=values,errors={})
        self.water=dict(verdict='PASS',errors=[])
        rows=[dict(frame=520+i,inclination_deg=90.*i/65.) for i in range(66)]
        rows.append(dict(frame=690,inclination_deg=90.,maximum_gap_mm=0.))
        self.joints=dict(verdict='PASS',projection_px=.001,assembly={'maximum_gap_mm':0.},rows=rows,errors=[])
        self.verify()

    def verify(self):
        workshop_checks(self.room,self.water,self.joints)

    def test_lost_time(self):
        self.room['samples']-=1
        self.assertRaises(ValueError,self.verify)

    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'end_state.json'
            first=b'{"cape":{"a":1,"b":[2,3]}}'
            path.write_bytes(b'{"cape":{"b":[2,3],"a":1}}')
            retain_order(path,first)
            self.assertEqual(path.read_bytes(),first)
            for change in (b'{"cape":{"a":1,"b":[3,2]}}',b'{"cape":{"a":true,"b":[2,3]}}'):
                path.write_bytes(change)
                self.assertRaises(ValueError,retain_order,path,first)
                self.assertEqual(path.read_bytes(),change)

    def test_stroke_error(self):
        self.room['distances_mm']['lateral'][1][0]=.36
        self.assertRaises(ValueError,self.verify)

    def test_thumb(self):
        self.room['distances_mm']['thumb_intersections'][1][0]=1
        self.assertRaises(ValueError,self.verify)

    def test_arm(self):
        self.room['distances_mm']['L_arm'][0][0]=-.0001
        self.assertRaises(ValueError,self.verify)

    def test_phase(self):
        self.water['errors']=['sea']
        self.assertRaises(ValueError,self.verify)

    def test_kink(self):
        self.joints['rows'][34]['inclination_deg']=22.
        self.assertRaises(ValueError,self.verify)

    def test_stack(self):
        self.joints['rows'][-1]['maximum_gap_mm']=1.2
        self.assertRaises(ValueError,self.verify)

    def test_similarity(self):
        camera=np.eye(4)
        r=dict(camera_world=camera,sensor_mm=36.,lens_mm=36.,frame=11)
        for k in (.00385,.01,.5,1.):
            camera[:3,3]=np.array([12.,-8.,110.])*k
            q=visual(r,np.array([13.,-6.,10.])*k)
            np.testing.assert_allclose(q,[652.8,334.4],atol=1e-7)
        self.assertRaises(ValueError,visual,r,np.array([0.,0.,120.]))

    def test_screen_right(self):
        a=math.radians(-8.)
        matrix=rotation([math.cos(a),0.,0.,math.sin(a)])
        np.testing.assert_allclose(matrix.T@matrix,np.eye(3),atol=1e-12)
        right=matrix@np.array([1.,0.,0.])
        self.assertAlmostEqual(math.degrees(math.atan2(right[1],right[0])),-16.)

    def test_catch_light(self):
        for width,height in [(1280,720),(854,480),(2560,1440)]:
            image=np.full((height,width,3),70,'u1')
            image[height//2,width//2]=255
            stats,crop=sample(image,[.5,.5])
            self.assertEqual(stats['over230'],1)
            self.assertEqual(stats['levels'][-1],255.)
            self.assertEqual(crop.shape,(6*stats['r'],10*stats['r'],3))
            self.assertRaises(ValueError,sample,image,[0.,.5])

    def test_composition(self):
        shot=dict(moon=[.4,.3],shade_right=.3,gap_px=128.)
        room=[True,False,False,False]
        data=[dict(frame=115,hidden={'framing':shot}),dict(frame=615,hidden={'room':room})]
        self.assertEqual(framing(data)['gap_px_frame'],[128.,115])
        room[3]=True
        self.assertRaises(ValueError,framing,data)
        room[3]=False
        shot.update(shade_right=.42,gap_px=-25.6)
        self.assertRaises(ValueError,framing,data)
