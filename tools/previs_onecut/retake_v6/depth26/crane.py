"""既撮影のクレーン端で保管されていない補間角を推定。"""
import json
import numpy as np
from PIL import Image
from solids import MASTER, _native, ASSETS
from hardware import gallery, rotate


def calibration():
    row = json.loads((MASTER / 'frames/0670.json').read_text())
    cam = row['camera']
    p = np.asarray(cam['projection'])
    view = np.linalg.inv(cam['camera_world'])[:3]
    view[1:] *= -1
    view = view @ row['vfx']['placement_check']['origin']
    src = gallery(ASSETS / 'v2_gallery_models', 7, (4, 25, 7))
    image = np.array(Image.open(MASTER / 'frames/0670.png')).astype(float)
    actual = image[:, :, 2] <= image[:, :, 0] + 18
    y, x = np.indices(actual.shape)
    area = (x > 258) & (x < 332) & (y > 333) & (y < 393-(x-276)*.17)
    area |= (x > 493) & (x < 530) & (y > 463) & (y < 510-(x-493)*.62)
    errors = []
    for a in np.arange(2.20, 2.555, .005):
        t = (src @ rotate(a).T + [22, 1, 103]).astype('f')
        z = np.full(actual.shape, np.inf, 'f')
        _native()(z, 1280, 720, t, len(t), view, p[0, 0]*640, p[1, 1]*360, 640, 360, .035)
        errors.append((int(((np.isfinite(z) != actual) & area).sum()), round(float(a), 4)))
    print(sorted(errors)[:6])


if __name__ == '__main__':
    calibration()
