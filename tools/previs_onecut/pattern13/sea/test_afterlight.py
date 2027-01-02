"""原画を変更せず、透過光と細かな泡の現像の性質を検査する。"""
import unittest
from unittest.mock import patch
import numpy as np

from afterlight import crossing, highlight
from sea import deck_light, froth
import tide


class Reading(unittest.TestCase):
    def test_hold_angle_and_distance(self):
        from sea.motion import bearing_at_mark, reading_hold
        data=dict(pointer_deck=[0,0,1.],front_pointer_deck=[0,0,.98])
        eyes={'eye.L':np.array([.2,0,1.2]),'eye.R':np.array([.2,0,1.])}
        facing=bearing_at_mark(data,eyes,np.array([0,0,1.6]))
        for k,v in zip(('camera','L','R'),(0.,45.,90.)):
            self.assertAlmostEqual(facing[k],v)
        with self.assertRaisesRegex(ValueError,'表裏'):
            bearing_at_mark(dict(data,front_pointer_deck=[0,0,1.]),eyes,np.ones(3))
        for size in (.5,1.):
            rows={g:dict(pointer_xy=[size*400,size*(200+2*(g-1546)),.5],
                         radius_px=size*(200.-(g-1546)),toward_mark_deg=facing)
                  for g in range(1546,1568)}
            r=reading_hold(rows)
            self.assertEqual(r['peak_shift_radii'],(.21,1567))
            self.assertEqual(r['scale_range'],[.895,1.])
            self.assertEqual(r['tilt_deg']['R'],[90.,90.])

    def test_finger_moves_to_rule(self):
        from sea.motion import approach
        def trace(hand,plate):
            rows={}
            for g in range(1531,1564):
                t=min(1.,max(.0,(g-1535)/11.))
                gap=106.-(hand+plate)*t
                rows[g]=dict(index_angle_deg=27.-(1535-g if g<1535 else t*23.),
                             index_xy=(537.,352.+hand*t),pointer_xy=(537.,458.-plate*t,.37),
                             index_gap_px=gap)
            return approach(rows)
        actual=trace(81.,7.)
        fixed=trace(.0,88.)
        reversed_hand=trace(-15.,103.)
        follow=trace(96.,-8.)
        for data in (actual,fixed,reversed_hand,follow):
            self.assertEqual(data['G'],[1535,1546,1563])
            self.assertAlmostEqual(data['travel_px'],88.)
            self.assertAlmostEqual(data['travel_deg'],23.)
        self.assertTrue(actual['finger_leads'])
        self.assertTrue(follow['finger_leads'])
        self.assertFalse(fixed['finger_leads'])
        self.assertFalse(reversed_hand['finger_leads'])


class Exposure(unittest.TestCase):
    def test_star_framing(self):
        from sea.bearing import star_view
        mat=np.eye(4)
        mat[:3,3]=(67.,-29.,4.)  # 星の投影は撮影機の位置に依存しない。
        camera=dict(matrix=mat.tolist(),focal=50.,sensor=32.,shift=(.125,.125))
        def view(star):
            return star_view(dict(exposure=camera,navigator=dict(star=star)))
        self.assertEqual(view([.1,0.,-1.])['px'],[680.,520.])
        self.assertTrue(view([0.,0.,-1.])['in_frame'])
        self.assertFalse(view([1.,0.,-1.])['in_frame'])
        self.assertAlmostEqual(view([0.,1.,0.])['axis_deg'],90.)
        self.assertIsNone(view([0.,1.,0.])['px'])
        self.assertIsNone(view([0.,0.,1.])['px'])

    def test_side_projection(self):
        from sea.bearing import sight_line
        camera=dict(matrix=np.eye(4).tolist(),focal=50.,sensor=32.,shift=(.125,.125))
        navigator=dict(frame={'eye.L':[380.,520.,2.]},sighting_eye='L',
                       hole=[[0.,0.,-1.],[.1,0.,-1.]])
        def view():
            return sight_line(dict(exposure=camera,navigator=navigator))
        self.assertEqual(view()['holes_px'],[[480.,520.],[680.,520.]])
        self.assertEqual(view()['eye_before_px'],100.)
        self.assertEqual(view()['line_error_px'],0.)
        navigator['frame']['eye.L'][1]+=7.
        self.assertEqual(view()['line_error_px'],7.)
        navigator['hole'].reverse()
        self.assertLess(view()['eye_before_px'],0.)
        navigator['hole'][0][2]=.1
        with self.assertRaises(ValueError):
            view()

    def test_rope_crossing(self):
        cards={g:dict(view=dict(focal=960.,rotation=np.eye(3)),moon=[0.,0.,-1.]) for g in range(1319,1332)}
        points=[dict(G=g,peak=132,center=[640.,360.]) for g in cards]
        self.assertEqual(crossing(points,cards)['step'],0)
        for changed in (dict(peak=110),dict(center=[550.,360.])):
            with self.assertRaises(ValueError):
                crossing([*points[:5],dict(points[5],**changed),*points[6:]],cards)
        with self.assertRaises(ValueError):
            crossing(points[1:],cards)

    def test_dark_rope(self):
        camera=dict(beacon=(1660.,360.,56.),view=dict(rotation=np.eye(3).ravel(),focal=690.),moon=(0.,.31,-1.))
        for level in [0,12,37,49,147,255]:
            image=np.full((72,128,3),level,'f')
            deck_light.expose(1324,camera,image)
            if level<=49 or level==255:
                self.assertTrue((image==level).all())
            else:
                self.assertGreater(image[14,64,1],level+60.)
                self.assertLess(image.max(),255.)

    def test_ring_glow(self):
        # 同じ開口に真鍮、指の陰、折り返しの麻地を順に置く。
        camera=dict(view=dict(focal=1500.),navigator=dict(frame={
            'ring':(640.,360.,.82),'wrist.R':(310.,260.,.96)}))
        def glow(g,bgr):
            image=np.empty((144,256,3),'f')
            image[:]=bgr
            deck_light.expose(g,camera,image)
            return image-bgr
        brass=glow(1515,[9.,34.,56.])
        self.assertGreater(brass[72,128,2],40.)
        self.assertLess(np.max(brass[:50]),.01)
        self.assertGreater(glow(1498,[35.,46.,83.])[52,62,2],27.)
        for color in ([111.,84.,61.],[65.,70.,75.],[31.,55.,90.],[0.,0.,0.]):
            self.assertLess(abs(glow(1515,color)[72,128]).max(),.06)
        for g in (1445,1533):
            self.assertEqual(abs(glow(g,[9.,34.,56.])).max(),0.)

    def test_dark_cloth_is_not_light(self):
        with self.assertRaises(ValueError):
            highlight(1306,np.zeros((720,1280,3),'uint8'))

    def test_crease_not_inverted(self):
        camera=dict(beacon=(1660.,360.,56.),view=dict(rotation=np.eye(3).ravel(),focal=690.),moon=(.0,.31,-1.))
        # ひだを等間隔の明度に置いて、照りの補正で暗部と明部が入れ替わらないか。
        # 同じ画素へ異なる濃度を入れ、周囲の勾配と分ける。
        for g in (1295,1300,1304,1311,1314,1318,1322,1324,1328,1331):
            previous=-1.
            for level in range(0,256,3):
                image=np.full((36,64,3),level,'f')
                deck_light.expose(g,camera,image)
                self.assertTrue(np.all(image>=previous),g)
                if level==0 or g==1295:
                    self.assertTrue((image==level).all())
                previous=image

    def test_fold_transmission(self):
        camera=dict(view=dict(rotation=np.eye(3).ravel(),focal=690.),moon=(.0,.24,-1.))
        for g in (1295,1298,1304,1312,1314,1317):
            steps=[]
            for level in range(0,150,3):
                cloth=np.full((72,128,3),132.,'f')
                cloth[:,63:66,:]=level
                deck_light.expose(g,camera,cloth)
                steps.append(cloth[:,64].copy())
            self.assertGreaterEqual(np.diff(steps,axis=0).min(),-.0001,g)
            if g==1295:
                self.assertEqual(steps[0].max(),0.)
            if g in (1298,1304,1312):
                self.assertGreater(steps[0].max(),12.)

    def test_shower_at_different_times(self):
        emission,origin,speed,area=froth.shower()
        self.assertTrue((area>0.).all())
        self.assertTrue((speed[:,0]<0.).all() and (speed[:,1]>0.).all())
        self.assertTrue((speed[:,2]>0.).all())
        # 各粒の上昇途中から時刻だけ進めて二階差分を取る。
        delta=1./30.
        with patch.object(froth,'wave',return_value=-1.):
            t=-.8
            samples=[]
            for now in (t-delta,t,t+delta):
                live=(emission<now)&(now<emission+2.*speed[:,2]/9.81)
                points=np.full_like(origin,np.nan)
                points[live]=froth.spray(now)[0]
                samples.append(points)
            acc=(samples[2]-2.*samples[1]+samples[0])/delta**2
            seen=acc[np.isfinite(acc[:,2])]
            self.assertGreater(len(seen),1000)
            self.assertLess(np.max(np.abs(seen-[0.,0.,-9.81])),1.e-8)

    def test_spray_subframes_and_size(self):
        frame=1352
        eye=np.array([-33.,30.,6.])
        gaze=np.array([9.,3.69,1.32])-eye
        gaze/=np.linalg.norm(gaze)
        side=np.cross(gaze,[0.,0.,1.])
        side/=np.linalg.norm(side)
        rotation=np.column_stack((side,np.cross(side,gaze),-gaze))
        card=dict(ship_x=tide.time(frame-1290)*tide.SPEED,shutter=.37,
                  view=dict(rotation=rotation.ravel(),eye=eye,focal=730.,center=(.5,.5)))
        small=froth.plate(frame,card,320)
        large=froth.plate(frame,card,640)
        self.assertEqual(large.shape,(360,640))
        self.assertTrue(np.isfinite(large).all() and np.all((0.<=large)&(large<=1.)))
        self.assertGreater(small.sum(),1.)
        self.assertGreater(large.sum(),2.*small.sum())
        self.assertTrue(np.array_equal(small,froth.plate(frame,card,320)))
        with self.assertRaises(ValueError):
            froth.plate(frame+1,card,320)


if __name__=='__main__':
    unittest.main()
