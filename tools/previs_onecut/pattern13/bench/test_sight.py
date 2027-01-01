"""両凸レンズを通る光線の校正。現像と同じPythonで実行。"""
import math
import unittest

import numpy as np

from sight import DEFAULTS, eye_field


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


if __name__=='__main__':
    unittest.main()
