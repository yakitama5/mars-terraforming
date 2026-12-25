"""境界照合で海の位相、雲の位置、見かけの接触を検出する。"""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import numpy as np

import sea_link,spacing
import skyline
from surf_motion import clock,clouds_and_surf
from review_edge import far_view
from tide_match import measure,change
from swell import Ocean,seconds


class Water:
    def __init__(self):
        self.wave=Ocean(nx=400,ny=175)

    def handoff(self,frame):
        return dict(profile=[self.wave.profile(seconds(n)) for n in (frame-1,frame,frame+1)])


class Sky:
    def state(self,frame):
        return dict(position=[.03*frame,-.37*frame,2020.],frame=frame)


class HandoffTests(unittest.TestCase):
    def test_distant_water(self):
        frames=np.full((8,180,320),18,dtype='u1')
        frames[:,121:,143:177]=138
        frames[4:,121:,143:177]=190
        frames[4:,:90]=255
        values=measure(frames)
        self.assertAlmostEqual(change(values['flanks_Y'],3)['delta'],0.)
        jump=change(values['path_Y'],3)
        self.assertGreater(jump['delta'],20)
        self.assertEqual(jump['abs_peak'],0.)
        np.testing.assert_allclose(values['peak_x'],.5)
        with self.assertRaises(ValueError):
            measure(np.zeros_like(frames))

    def test_distant_parallax(self):
        image=np.random.default_rng(8).random((36,64))
        before=dict(sensor_mm=36.,lens_mm=36.,camera_world=np.eye(4))
        move=np.eye(4)
        move[:2,3]=[1.,2.]
        after={**before,'camera_world':move}
        warp=far_view(image,before,after,64.)
        np.testing.assert_allclose(warp[3:-3,3:-3],image[1:-5,4:-2])
        warp=far_view(image,before,after,128.)
        np.testing.assert_allclose(warp[3:-3,3:-3],.5*(image[2:-4,3:-3]+image[2:-4,4:-2]))

    def test_spray_times(self):
        def data(i):
            return i,dict(sea=dict(time_s=seconds(420+i),minimum=.675,whitecaps=.035))
        for hz,step in [(30,1),(15,2)]:
            self.assertEqual(clock([data(i) for i in range(1,7,step)],hz,420)['frames'],hz//5)
            with self.assertRaises(ValueError):
                clock([data(1),data(1+2*step)],hz,420)
        with self.assertRaises(ValueError):
            clock([data(1),data(2)],30,419)
        malformed=data(1)
        malformed[1]['sea']['minimum']=-.01
        with self.assertRaises(ValueError):
            clock([malformed],15,420)

    def test_surf_displacement(self):
        image=np.random.default_rng(7).normal(40,12,(360,640)).astype('f')
        r=clouds_and_surf(np.roll(image,(1,3),(0,1)),image,(.5,.47,.59))
        for key in ('crest','cloud'):
            self.assertGreater(r[key]['n'],12)
            np.testing.assert_allclose(r[key]['median_xy'],[3.,1.],atol=.06)

    def test_coat_follows_the_camera(self):
        with TemporaryDirectory() as tmp,patch.object(skyline,'OUT',Path(tmp)):
            root=Path(tmp)
            source=root/'run'/'limbs.json'
            source.parent.mkdir()
            skin={k:{'xyz':[0.,0.,-8.82]} for k in ('withers','sacrum')}
            legs=[None,dict(joint_world=[[0.,-1.,-10.]]*4)]
            source.write_text(json.dumps([dict(frame=718+i,action=dict(skin=skin),legs=legs)
                                          for i in (1,2,3)]))
            settings=dict(dependencies={'run/limbs.json':skyline.digest(source)})
            rows=[]
            for x in (0.,2.,7.):
                matrix=np.eye(4)
                matrix[0,3]=x
                rows.append(dict(camera_world=matrix.tolist(),lens_mm=36.))
            (root/'camera.json').write_text(json.dumps(dict(rows=rows)))
            meter=skyline.coat_meter(root,settings)
            for h,w in ((720,1280),(480,854)):
                rgb=np.zeros((h,w,3),np.uint8)
                rgb[:,int(.42*w):int(.58*w)]=16
                self.assertAlmostEqual(meter(1,rgb)['flank']['Y'][3],16.)
                self.assertEqual(meter(2,rgb)['flank']['below2'],1.)
                self.assertIsNone(meter(3,rgb)['flank'])
            source.write_text('[]')
            with self.assertRaises(ValueError):
                skyline.coat_meter(root,settings)

    def test_sea(self):
        water=Water()
        sky=Sky()
        before=json.loads(json.dumps(sea_link.summary(water,sky,420)))
        with TemporaryDirectory() as tmp:
            result=sea_link.verify(Water(),Sky(),before,420,Path(tmp))
            self.assertEqual(result['verdict'],'PASS')
            for name in ('sky_next','sea'):
                stale={**before,name:sea_link.summary(water,sky,419)[name]}
                with self.assertRaises(ValueError):
                    sea_link.verify(water,sky,stale,420,Path(tmp))
            before['sea']['profile'][-1]['grid_sha256']['foam']='corrupt'
            with self.assertRaises(ValueError):
                sea_link.verify(water,sky,before,420,Path(tmp))

    def test_visible_crossing(self):
        left=np.array([-1.,0.,9.])
        right=np.array([2.,0.,9.])
        point=np.array([1.,0.,8.])
        self.assertEqual(spacing.separation(point,left,right),1.)
        self.assertEqual(spacing.separation(point[:2],left[:2],right[:2]),0.)
        self.assertEqual(spacing.separation(right+(3.,0.,0.),left,right),3.)
        with self.assertRaises(ValueError):
            spacing.separation(point,left,left)
