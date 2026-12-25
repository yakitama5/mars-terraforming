"""打ち上げ時の係留条件、シャッター内の軌道、白い領域の集計。"""
import unittest
import numpy as np
from release import launch_checks
from launch_motion import optics,sample,white_island,rings,streak,light_counts,plate_steps


class Clamps(unittest.TestCase):
    def setUp(self):
        ok=dict(verdict='PASS',errors=[])
        self.entry=dict(**ok,moored=dict(tested=38,peak=.04),error_mm=.001)
        self.deck=dict(**ok,samples=1444,tests=[[1.25,203.]])
        rows=[]
        for i in range(1441):
            if i%4!=0 and not 900<=i<=1024:
                continue
            n=i/4
            a=-2.55*max(0.,min((n-242.)/17.,1.))
            rows.append(dict(frame=n,jaw=[[7000.,0.,a] for _ in range(4)],
                             offset_mm=.021,engine_mm=.001,altitude=.0))
        self.rig=dict(**ok,samples=1441,gap_mm=[.02,305],opening_m=[[2.33,2.46,128]]*5,
                      camera_to_jaw=[1.5,327],track=rows,beacon_margin_px=[17.,4.],release=[248.25]*4)
        self.verify()

    def verify(self):
        launch_checks(self.entry,self.deck,self.rig)

    def test_clock(self):
        del self.rig['track'][256]
        self.assertRaises(ValueError,self.verify)

    def test_early_cut(self):
        for row in self.rig['track']:
            if row['frame']>=249.:
                row['jaw'][1][2]=-2.55*7/17
        self.assertRaises(ValueError,self.verify)

    def test_kickback(self):
        q=next(r for r in self.rig['track'] if r['frame']==246.5)
        q['jaw'][0][2]+=.091
        self.assertRaises(ValueError,self.verify)

    def test_clash(self):
        self.deck['tests'].append([.46,173.75])
        self.assertRaises(ValueError,self.verify)

    def test_nozzle(self):
        self.rig['track'][257]['engine_mm']=1.00002
        self.assertRaises(ValueError,self.verify)

    def test_loose(self):
        self.entry['moored']['tested']=37
        self.assertRaises(ValueError,self.verify)

    def test_beacon(self):
        self.rig['beacon_margin_px']=[-.13,90.]
        self.assertRaises(ValueError,self.verify)

    def test_unseated(self):
        self.rig['release'][3]=243.
        self.assertRaises(ValueError,self.verify)

    def test_nan(self):
        self.rig['track'][276]['offset_mm']=float('nan')
        self.assertRaises(ValueError,self.verify)


class Fire(unittest.TestCase):
    def test_plate(self):
        for mode,step in [('keys',1),('preview',2),('final',1)]:
            stop=250 if mode=='final' else 245
            data=[dict(frame=i,panel_Y=216.-(i-240)*.51) for i in range(239,stop,step)]
            self.assertTrue(plate_steps(data,mode)['valid'])
            self.assertRaises(ValueError,plate_steps,data[1:],mode)
            for row in data:
                if row['frame']>=241:
                    row['panel_Y']-=25.
            self.assertFalse(plate_steps(data,mode)['valid'])

    def test_resumed_lighting(self):
        def lines(n,lamps,emitters,kind='tree'):
            return [f'| Number of lights sent to the device: {lamps}',
                    f'| Use light {kind} with {emitters} emitters.',
                    f"FRAME_DONE {{'frame': {n}, 'sha256': '{'d'*64}'}}"]
        early=lines(90,6,6,'tree')
        single=lines(244,16,16)
        end=lines(360,3,3)
        self.assertEqual(light_counts(early+single+end),light_counts(end+single+early))
        for bad in (lines(244,16,2334848),lines(160,6,6,'distribution'),lines(360,8,8),
                    lines(244,16,16,'distribution'),single[1:],single[-1:]):
            self.assertRaises(ValueError,light_counts,early+bad)

    def test_connections(self):
        # 8近傍、二つの島がつながる場合と枝が分かれる場合。
        mask=np.array([[1,1,0,0,1,0,0],[0,0,1,1,0,0,1],[0,1,0,0,1,0,1],
                       [1,0,1,0,0,0,1],[0,0,0,0,0,0,0],[1,1,1,0,0,0,0]],bool)
        self.assertEqual(white_island(mask),9)
        self.assertEqual(white_island(mask[::-1].T),9)
        self.assertEqual(white_island(np.zeros_like(mask)),0)
        self.assertEqual(white_island(np.ones_like(mask)),mask.size)

    def test_display(self):
        img=np.full((12,12,3),110,'u1')
        img[3:6,2:7]=250
        img[7,1]=255
        img[10,:]=[255,253,233]
        v=sample(301,img)
        self.assertAlmostEqual(v['white'],16/144)
        self.assertAlmostEqual(v['patch'],15/144)
        self.assertGreater(v['clipped'],v['white'])

    def test_rims(self):
        ports={}
        for i,xy in enumerate([(0.,0.),(5.,0.),(-5.,0.),(0.,5.),(0.,-5.)]):
            m=np.eye(4)
            m[:2,3]=xy
            ports['F1 port '+str(i)]=m.tolist()
        cape=dict(moored_local=ports,orientation=[1.,0.,0.,0.],origin=[0.,0.,0.])
        c=np.diag([1.,-1.,-1.,1.])
        c[2,3]=-2.
        rows=[dict(frame=f,camera_world=c,sensor_mm=36.,lens_mm=12.) for f in (248,330,360)]
        early,mid,end=optics(rows,cape)
        self.assertFalse(early['inside'])
        self.assertTrue(mid['inside'])
        self.assertTrue(end['inside'])
        self.assertEqual(end['centres'][0],[640.,360.])
        self.assertAlmostEqual(end['height'],25.191421,places=4)
        self.assertGreater(end['speed'],mid['speed'])
        self.assertEqual(early['speed'],0.)
        data=np.array(list(ports.values()))[:,:3,3]
        for width,height in [(1280,720),(854,480)]:
            raw=np.zeros((height,width,3),np.uint8)
            blank=rings(rows[-1],data,cape,end['height'],raw)
            def run(i):
                return dict(frame=i,rims=rings(rows[-1],data,cape,end['height'],raw))
            self.assertEqual(streak([run(338)],1),[])
            for x,y in end['centres']:
                x=round(x*width/1280)
                y=round(y*height/720)
                raw[y-12:y+12,x-12:x+12]=203
            self.assertEqual(streak([run(i) for i in range(335,342,2)],2),[335,337,339,341])
            group=[run(335),run(336),dict(frame=337,rims=blank),run(338)]
            self.assertEqual(streak(group,1),[335,336])
