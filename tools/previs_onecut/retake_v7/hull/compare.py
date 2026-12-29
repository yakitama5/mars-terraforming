"""3版の同じ撮影位置で銀箔の肩、筋、翼の反射を等倍で比較する。"""
import sys

import cv2
import numpy as np

from review import Review, label, measure, HIGHLIGHTS
from develop import clock7, dump, write

REGIONS = [
    (1, 90, 260, 508, 'Shoulder', HIGHLIGHTS[90]),
    (1, 106, 482, 370, 'MLI', HIGHLIGHTS[106]),
    (7, 262, 40, 310, 'Shoulder', (120, 340, 200, 180)),
    (7, 279, 254, 293, 'Creases and array', (392, 371, 120, 76)),
    (7, 279, 254, 293, 'Blue cells', (525, 461, 87, 38)),
    (7, 296, 308, 273, 'Pressing', (490, 370, 57, 63))]


def compare(*names):
    source = [Review(n) for n in names]
    assert len(source) >= 2
    target = source[-1].work
    stats, sheet = [], []
    for scene, f, left, top, title, rect in REGIONS:
        g = clock7.HEAD[scene-1] + f
        assert all(g in item.rows for item in source)
        pictures = [source[0].images(scene, f)[0]] + [r.images(scene, f)[1] for r in source]
        x, y, w, h = rect
        row, data = [], {}
        for tag, im in zip(('V6', *names), pictures, strict=True):
            row.append(label(im[top:top+212, left:left+390], f'S{scene} F{f}   {title}   /   {tag}'))
            a = im[y:y+h, x:x+w]
            grey = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
            stats0 = measure(a)
            stats0['rgb'] = a.mean(axis=(0, 1))[::-1].tolist()
            for level in (230, 240, 245):
                stats0[str(level)] = int((grey >= level).sum())
            data[tag] = stats0
        if title != 'Blue cells':
            sheet.append(np.hstack(row))
        stats.append(dict(scene=scene, F=f, G=g, title=title, rect=rect, values=data))
    write(target / 'folds.png', np.vstack(sheet))
    dump(target / 'folds.json', stats)
    print('VERIFIED', target / 'folds.png')


if __name__ == '__main__':
    compare(*sys.argv[1:])
