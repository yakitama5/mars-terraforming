"""クロップと測定専用の CPU 投影。元のカメラ・同じ時刻の変形済み三角形を使う。"""
import sys
sys.dont_write_bytecode = True
from cloth_config import BASE, STORE, SHOTS, write
import cv2
import numpy as np
sys.path.insert(0, str(BASE/'retake_v6/rest81'))
from front import surfaces


def project(f):
    with np.load(STORE/f'scan{f}.npz') as src, np.load(STORE/f'check{f}.npz') as extra:
        u, v, z = src['xyz'].T
        p = src['focal']
        pix = np.stack((640.-u*p/z, 360.+v*p/z, -z), axis=1)
        depth, t, b = surfaces(pix, src['triangles'], 1280, 720)
        visible = t >= 0
        corners = src['triangles'][t[visible]]
        assert np.isfinite(depth[visible]).all()
        weights = b[visible]

        def field(key):
            values = extra[key] if key in extra else src[key]
            a = np.zeros((720, 1280)+values.shape[1:], 'f')
            a[visible] = np.einsum('ij...,ij->i...', values[corners], weights)
            return a

        arm = field('Cuff weave') > .92
        head = field('Portrait head') > .92
        hand = field('K40 skin') > .92
        face = head & (field('S04_HairZone') < .16)
        # 深度値は生え際から離れた地肌にも立つので、実際の頭髪領域と重ねる。
        hair = head & (field('S04_HairZone') > .92) & (field('S04_HairDepth') > .75)
        assert not np.any(hair & face)
        assert not np.any(arm & (hand | head))
        lip = field('C7 valley')
        glaze = field('S04_Tzone')
        return dict(arm=arm, face=face, hand=hand, hair=hair, valley=lip, sebum=glaze)


def inspect():
    rows = {}
    cells = []
    for f in SHOTS:
        m = project(f)
        rows[f] = {k: int(v.sum()) for k, v in m.items() if v.dtype == bool}
        for kind, mask in [('valley','arm'), ('sebum','face'), ('valley','face')]:
            quant = np.percentile(m[kind][m[mask]], [0, 1, 10, 25, 50, 75, 90, 99, 100])
            rows[f][kind+'_'+mask] = quant.tolist()
        grid = np.zeros((720,1280,3), np.float32)
        grid[m['hand']] = (48., 95., 15.)
        grid[m['hair']] = (51., 35., 29.)
        cloth = m['arm']
        depth = np.clip(.5+m['valley'][cloth]/3.0, 0, 1)
        grid[cloth] = ((1.-depth[:,None])*[118,142,159]+depth[:,None]*[3,30,200])
        mask = m['face']
        skin = m['sebum'][mask]
        grid[mask] = (1.-skin[:,None])*[79,71,82]+skin[:,None]*[31,147,249]
        grid = grid.astype('uint8')
        cv2.putText(grid, str(f), (720,140), cv2.FONT_HERSHEY_SIMPLEX, .7, (255,255,255))
        cells.append(grid[104:720,700:1280])
    write(STORE/'zones.json', rows)
    cells.append(np.zeros_like(cells[0]))
    assert cv2.imwrite(str(STORE/'zones.png'), np.vstack((np.hstack(cells[:3]),np.hstack(cells[3:]))))


if __name__ == '__main__':
    inspect()
