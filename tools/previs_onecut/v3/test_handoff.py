import unittest
import numpy as np

from handoff import incoming,terminal,predict


class Continuity(unittest.TestCase):
    def setUp(self):
        x=.0001
        rot=np.eye(4)
        rot[:2,:2]=[[np.cos(x),-np.sin(x)],[np.sin(x),np.cos(x)]]
        rot[:3,3]=[0,.11,-.05]
        common=dict(shutter_frames=.5,fps=30,focus_m=12.,sensor_mm=36.,fstop=11.,
                    view_transform='AgX',look='AgX - Medium High Contrast')
        a=dict(frame=717,camera_world=np.eye(4).tolist(),lens_mm=27,exposure_ev=0.,**common)
        b=dict(frame=718,camera_world=rot.tolist(),lens_mm=27.01,exposure_ev=-.005,
               velocity_world_m_s=[0,3.3,-1.5],angular_velocity_world_rad_s=[0,0,x*30],**common)
        self.state=dict(samples=[a,b,dict(b,frame=719)])
        self.base=terminal(self.state,718)
        self.rows=[predict(self.base,t) for t in (0.,.75,1.,1.25,2.,3.)]

    def test_continue(self):
        self.assertEqual(self.base['frame'],718)
        self.assertEqual(incoming(self.base,self.rows)['verdict'],'PASS')
        self.assertAlmostEqual(self.rows[2]['lens_mm'],27.02)
        self.assertAlmostEqual(self.rows[2]['exposure_ev'],-.01)
        self.assertAlmostEqual(self.rows[2]['camera_world'][1][0],np.sin(.0002))

    def test_frozen_shutter(self):
        self.rows[3]['camera_world']=self.rows[2]['camera_world']
        self.assertEqual(incoming(self.base,self.rows)['verdict'],'FAIL')

    def test_changed_exposure(self):
        self.rows[1]['exposure_ev']+=.3
        self.assertEqual(incoming(self.base,self.rows)['verdict'],'FAIL')

    def test_record_changed(self):
        self.state['samples'][1]['velocity_world_m_s'][1]=1.
        with self.assertRaises(ValueError):
            terminal(self.state,718)

    def test_missing(self):
        with self.assertRaises(ValueError):
            incoming(self.base,self.rows[1:])
        with self.assertRaises(ValueError):
            terminal(self.state,720)
