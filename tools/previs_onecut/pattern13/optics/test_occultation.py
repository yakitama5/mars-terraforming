"""地平線の裏に収まるかを、球、稜線、補間の異常例で検査。"""
import math
from pathlib import Path
from types import SimpleNamespace as Data
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'retake_v9'))
from occultation import shadow, bounds


class Skyline(unittest.TestCase):
    def test_tangent(self):
        # 半径3、中心から5の距離。接点は z=9/5、原点から見た極との角は acos(3/5)。
        self.assertAlmostEqual(shadow(np.array([[0.,0.,5.]]),(0.,0.,3.),3.,3.),math.sqrt(7.2))

    def test_ridge(self):
        # 内球の陰に入らずに山頂だけが見える場合を含む。
        self.assertAlmostEqual(shadow(np.array([[0.,0.,5.]]),(0.,0.,4.),4.,5.),math.sqrt(29.8))
        for z in (-5.,3.99):
            with self.assertRaises(ValueError):
                shadow(np.array([[0.,0.,z]]),(0.,0.,4.),4.,5.)

    def test_box(self):
        near=(118.,-117.,1729.)
        a=np.array([[116.,-116.,1755.]])
        b=np.vstack([a,[116.,-116.,1791.]])
        self.assertLess(shadow(a,near,1730.7,1740.1),558.)
        self.assertGreater(shadow(b,near,1730.7,1740.1),558.)

    def test_curve(self):
        # 整数フレームの外に出た制御点を取りこぼさない。
        a=Data(interpolation='BEZIER',co=Data(x=1.,y=2.),handle_right=Data(y=4.))
        b=Data(interpolation='BEZIER',co=Data(x=2.,y=2.),handle_left=Data(y=1.))
        spline=Data(keyframe_points=[a,b],mute=False,extrapolation='CONSTANT',modifiers=[])
        self.assertEqual(bounds(spline,1.,2.),(1.,4.))
        a.interpolation='LINEAR'
        self.assertEqual(bounds(spline,1.,2.),(2.,2.))
        spline.modifiers.append('NOISE')
        with self.assertRaises(ValueError):
            bounds(spline,1.,2.)


if __name__=='__main__':
    unittest.main()
