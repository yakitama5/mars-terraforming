"""両凸レンズを通る光線の校正。現像と同じPythonで実行。"""
import math
import unittest

import numpy as np

from sight import DEFAULTS, eye_field


class Rubbing(unittest.TestCase):
    def cards(self,r=.019):
        rows={}
        for g in range(1902,1949):
            angle=(g-1902)*math.pi/10.
            camera=np.eye(4)
            camera[:3,3]=[.001*(g-1902),.0,1.]
            cloth=np.eye(4)
            cloth[:3,3]=[r*math.cos(angle),r*math.sin(angle),.0]
            rows[g]=dict(lens=np.eye(4),cloth=cloth,exposure=dict(matrix=camera,shift=[0.,0.],
                         sensor=36.,focal=36.,type='PERSP'))
        return rows

    def test_pressure_and_transfer(self):
        from review import handling, load_check
        from copy import deepcopy
        cards={g:dict(cloth_mm=[-5.-13.*math.cos((g-1922)*math.pi/6.),.0])
               for g in range(1922,1949)}
        for g,rise in enumerate([-.037,.057,.43,1.19,2.28,3.5,7.19,14.],1955):
            cards[g]=dict(bed=dict(sand_mm=rise))
        for g,axis in enumerate([10.54,4.8,2.36,.65,0.,0.],1981):
            cards[g]=dict(tube=dict(offer=dict(lateral_mm=axis)))
        stats=handling(cards)
        self.assertEqual(stats['passes'],2)
        load_check(stats)
        for g,bad,why in [(1939,dict(cloth_mm=[-2.,.0]),'研磨'),
                          (1956,dict(bed=dict(sand_mm=-.1)),'皿'),
                          (1958,dict(bed=dict(sand_mm=2.2)),'皿'),
                          (1983,dict(tube=dict(offer=dict(lateral_mm=4.2))),'着座'),
                          (1986,dict(tube=dict(offer=dict(lateral_mm=.12))),'着座')]:
            alt=deepcopy(cards)
            if g==1939:
                for k in range(1937,1944):
                    alt[k]=bad
            else:
                alt[g]=bad
            with self.assertRaisesRegex(ValueError,why):
                load_check(handling(alt))

    def test_fingers_on_lift(self):
        from review import tips
        from copy import deepcopy
        fingers=('index','thumb')
        rows={g:dict(grip=dict.fromkeys(fingers,-.21),
                     pinch_view={k:dict(rays=113,reached=72,centre=[540.,303.])
                                 for k in fingers}) for g in range(1950,1968)}
        rows[1957]['pinch_view']['thumb']['reached']=7
        self.assertEqual(tips(rows)['minimum']['thumb'],(7,1957))
        trial=deepcopy(rows)
        del trial[1956]['pinch_view']
        with self.assertRaisesRegex(ValueError,'G1956'):
            tips(trial)
        for name in fingers:
            for delta in (dict(rays=112),dict(reached=0),dict(reached=114),
                          dict(centre=[1280.,302.]),dict(centre=[540.,-.1])):
                trial=deepcopy(rows)
                trial[1959]['pinch_view'][name].update(delta)
                with self.assertRaisesRegex(ValueError,'G1959'):
                    tips(trial)
            for distance in (-.501,.001):
                trial=deepcopy(rows)
                trial[1964]['grip'][name]=distance
                with self.assertRaisesRegex(ValueError,'G1964'):
                    tips(trial)

    def test_flying(self):
        from review import sweep,confirm
        plate=self.cards()
        report=sweep(plate)
        confirm(report)
        self.assertEqual(report['turns'],1.1)
        self.assertAlmostEqual(report['peak_step']['px'],1.28)
        # 皿と手は連動していてもカメラだけが跳ぶ。方向を変えて布を滑らせる例とは別に扱う。
        plate[1929]['exposure']['matrix'][1,3]=.028
        report=sweep(plate)
        self.assertEqual(report['peak_second_difference']['G'],1929)
        self.assertRaises(ValueError,confirm,report)

    def test_small_or_stopped(self):
        from review import sweep,confirm
        self.assertRaises(ValueError,confirm,sweep(self.cards(.006)))
        self.assertRaises(ValueError,sweep,self.cards(.0))
        plates=self.cards()
        plates[1932]['lens'][2,3]=1.1
        self.assertRaises(ValueError,sweep,plates)


class Field(unittest.TestCase):
    camera=np.array(((1.,0.,0.,0.),(0.,0.,-1.,-.82),(0.,1.,0.,0.),(0.,0.,0.,1.)))

    def field(self,y,lens=None,x=0.,**options):
        return eye_field(np.eye(4) if lens is None else lens,self.camera,
                         np.array((x,y,0.)),dict(DEFAULTS,**options))

    def test_air(self):
        # 空気だけなら第一面での半径を撮影機からの距離比で拡大した幅。
        result=self.field(.23,x=.007,ior=1.)
        r,a=DEFAULTS['curve'],DEFAULTS['polished']
        d=.82+math.sqrt(r*r-a*a)-.5*DEFAULTS['edge']-math.sqrt(r*r-(.94*a)**2)
        self.assertEqual(result['count'],113)
        self.assertEqual(result['offset_mm'],[-7.,0.])
        for size in result['size_mm']:
            self.assertAlmostEqual(size,2.*.94*a*1.05/d*1000.,delta=.001)

    def test_turn_over(self):
        # 対称形なので、裏返しても回転軸が同じなら写る範囲は変わらない。
        flipped=np.diag((-1.,-1.,1.,1.))
        self.assertEqual(self.field(.283,x=.008),self.field(.283,flipped,x=.008))
        self.assertIsNone(self.field(-.091))

    def test_focus(self):
        samples=[self.field(distance) for distance in (.11,.23,.385)]
        for sample in samples:
            self.assertEqual(sample['count'],113)
            self.assertEqual(sample['offset_mm'],[0.,0.])
            self.assertEqual(*sample['size_mm'])
        near,focus,far=[row['size_mm'][0] for row in samples]
        self.assertLess(focus,3.)
        self.assertLess(focus*10.,min(near,far))


class Aperture(unittest.TestCase):
    def test_bright_line(self):
        from aperture import radius
        # 頂点が3点とも口の外にありながら三角形が光軸を横切る故障。
        xyz=np.array([[[.038,-.001,.0],[.038,.002,.0],[-.038,-.001,.0001]]])
        self.assertLess(radius(xyz),.0)
        xyz[0,2,0]=.037
        self.assertGreater(radius(xyz),.036)

    def test_record(self):
        from continuity import verify_cell
        parts=[dict(name=f"Screw.{k:03d}",triangles=16,radius_mm=34.+k*.005)
               for k in range(16)]
        data=dict(parts=parts,triangles=256,radius_mm=34.)
        second=dict(data,parts=[dict(part) for part in reversed(parts)])
        verify_cell(data,second)
        second['parts'][0]['radius_mm']+=.008
        with self.assertRaises(ValueError):
            verify_cell(data,second)
        with self.assertRaises(ValueError):
            verify_cell(data,dict(data,triangles=255))
        with self.assertRaises(ValueError):
            verify_cell(data,dict(data,radius_mm=31.))


class Candle(unittest.TestCase):
    def test_white_shoulder_is_not_emission(self):
        from readability import passage
        # 炎の消えたG1778。中心から60画素下に大きな蝋肩、左には別の反射がある。
        im=np.zeros((720,1280,3),'uint8')
        card={'plume':(612.,357.,2.)}
        im[414:451,579:650]=(126,213,245)
        im[323:393,357:390]=(119,189,238)
        self.assertIsNone(passage(im,card,leaving=True))
        im[328:379,597:628]=(97,169,239)
        self.assertEqual(passage(im,card,leaving=True)['area'],1581.)


if __name__=='__main__':
    unittest.main()
