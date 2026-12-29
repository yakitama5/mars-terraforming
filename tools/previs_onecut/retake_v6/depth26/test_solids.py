"""元カメラ・別カメラの両方で検査。"""
import json
import unittest
import numpy as np

from solids import MASTER, STEEL, ASSETS, depth, _meshes, _arms
from hardware import gallery, rotate


def read(f):
    return json.loads((MASTER / 'frames' / f'{f:04}.json').read_text())


class Solids(unittest.TestCase):
    def test_camera(self):
        # 空へ向けた新カメラ、非対称な画角。三角形は光軸に垂直な平面上。
        row = read(403)
        pad = np.array(row['vfx']['placement_check']['origin'])
        view = np.diag([1., -1., -1., 1.])
        view[:3, 3] = [10, 30, 200]
        cam = row['camera']
        cam['camera_world'] = (pad @ view).tolist()
        cam['projection'][0][:3] = [2., 0., .25]
        cam['projection'][1][:3] = [0., 3., -.25]
        cam['clip_m'] = [.2, 6.]
        triangle = np.array([[[-1, -1, 0], [1, -1, 0], [0, 1, 0]]], 'f')
        layers = np.concatenate([triangle + [10, 30, z] for z in (207, 205, 204, 200.125)])
        result = depth(row, 160, 96, additional=layers)
        self.assertEqual(result.dtype, np.float32)
        self.assertEqual(result.shape, (96, 160))
        self.assertTrue(np.isinf(result[-1]).all())
        y, x = np.where(result == 4.)
        self.assertEqual((x.min(), x.max(), y.min(), y.max()), (20, 99, 0, 70))
        self.assertAlmostEqual(result[36, 60], 4.)
        self.assertTrue(np.isinf(depth(row, 160, 96, additional=layers[[0, 3]])).all())

    def test_pose(self):
        _, _, jaws = _meshes()
        first, mid, last = (list(_arms(jaws, read(f))) for f in [345, 346, 365])
        for arm in range(4):
            i = 5*arm
            self.assertAlmostEqual(first[i+1][:, :, 2].max(), 4.22, places=3)
            self.assertAlmostEqual(first[i+1][:, :, 2].max()-mid[i+1][:, :, 2].max(),
                                   .0225, places=3)
            self.assertGreater(np.linalg.norm(last[i].mean((0, 1))-first[i].mean((0, 1))), 1.)
        np.testing.assert_allclose(first[1], list(_arms(jaws, read(134)))[1])
        np.testing.assert_allclose(last[1], list(_arms(jaws, read(697)))[1])

    def test_gallery(self):
        cable = gallery(ASSETS / 'v2_gallery_models', 5, (31, .52, .28))
        cable = cable @ rotate(-np.pi/2, 1).T + [-3, -5.9, 21]
        with np.load(STEEL / 'mesh145.npz') as data:
            np.testing.assert_allclose(cable[data['ids']], data['tri'], atol=2e-6, rtol=0)

    def test_original(self):
        row = read(403)
        full = depth(row, 480, 270)
        # 3倍の解像度における中央のサンプルは同一光線。
        small = depth(row, 160, 90)
        np.testing.assert_array_equal(full[1::3, 1::3], small)
        self.assertTrue(.70 < np.isfinite(small).mean() < .73)
        with self.assertRaises(ValueError):
            depth(row, additional=np.zeros((2, 3)))


if __name__ == '__main__':
    unittest.main()
