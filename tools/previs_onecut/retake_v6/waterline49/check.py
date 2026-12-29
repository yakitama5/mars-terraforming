"""記録値との照合と、原画に対する投影の等倍比較。追加撮影なし。"""
from pathlib import Path
import sys
import time
import json
import hashlib

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'master'),str(ROOT/'scene05')]
from plume27 import shutter
from depth26.solids import depth
from waterline49.waterfront import OUT, layers, projection
from waterline49.geometry import setup, filter26, clearance, flow

FRAMES = OUT.parent/'scene05/launch26B/frames'


def check(row):
    f = row['frame']
    main, model = setup()
    p, v, c = model.expose(f, main.fan)
    d = flow.drops(f)
    radius = filter26.radii(f, d, clearance.radii(f, d))
    for key, values in dict(fluid=p, speed=v, coverage=c, radii=radius).items():
        assert hashlib.sha256(values.astype('f').tobytes()).hexdigest() == row['additional_water'][key], key
    for key, fn in [('primary',model.drops), ('secondary',model.splinters)]:
        proof = model.sample(*fn(model.spray, main, f))
        assert proof['sha256'] == row['vfx']['spray'][key]['sha256'], key
    if 253 < f < 479:
        from types import SimpleNamespace as Box
        rebound = model.Rebound(Box(sc=None, cape=Box(root=None), deluge=main))
        rebound.update(f)
        assert rebound.audit['sha256'] == row['vfx']['deck_proof']['sha256']


def test():
    stats = []
    rows = []
    for f in [255,276,309,345,400]:
        row = json.loads((FRAMES/f'{f:04}.json').read_text())
        check(row)
        old = cv2.imread(str(FRAMES/f'{f:04}.png'))
        h,w = old.shape[:2]
        steel = depth(row,w,h)
        sample = shutter.exposure(row,f-144) if shutter.count(f-144)>1 else None
        center = projection(row,w,h)[11]
        start = time.monotonic()
        mask,z = layers(row,w,h,sample=sample)
        elapsed = time.monotonic()-start
        assert mask.shape == z.shape == (h,w) and mask.dtype == z.dtype == np.float32
        assert 0 <= mask.min() <= mask.max() <= 1 and np.array_equal(mask==0, np.isposinf(z))
        visible = mask*(z < steel)
        near = visible*(z < center)
        overlay = old*(1-.55*near[:,:,None])+np.array([85,255,35])*(.55*near[:,:,None])
        start = time.monotonic()
        wet,d = layers(dict(row,torrent39={'test':True}),w,h,sample=sample)
        wet_elapsed = time.monotonic()-start
        wet = wet*(d < steel)*(d < center)
        s = np.s_[360:572,130:543]
        strip = np.hstack([old[s],overlay[s],cv2.cvtColor((255*near[s]).astype('u1'),cv2.COLOR_GRAY2BGR),
                           cv2.cvtColor((255*wet[s]).astype('u1'),cv2.COLOR_GRAY2BGR)]).astype('u1')
        cv2.putText(strip, f'F{f}', (6,22), cv2.FONT_HERSHEY_SIMPLEX, .57, (0,255,255),1,cv2.LINE_AA)
        rows.append(strip)
        stats.append(dict(frame=f,seconds=elapsed,seconds39=wet_elapsed,area=float(near[s].sum()),
                          area39=float(wet[s].sum()),dense=int(np.sum(near[s]>.9))))
        if f == 309:
            before = cv2.imread(str(OUT.parent/'director/plume01/after/2242.png'))
            # 深度制限と水の寄与を見せる対照のみ。放射輸送には使わない。
            approx = before+(old.astype('f')-before)*cv2.GaussianBlur(near,(5,5),.58)[:,:,None]
            cv2.imwrite(str(OUT/'junction.png'),np.hstack([old[s],before[s],approx[s]]).astype('u1'))
            cv2.imwrite(str(OUT/'309.png'),(near*255).astype('u1'))
            a,b = layers(row,427,240,offset=-.2)
            assert a.shape == b.shape == (240,427) and a.sum()>0
            a,b = layers(row,w,h)
            assert np.array_equal(mask,a) and np.array_equal(z,b)
    cv2.imwrite(str(OUT/'projection.png'),np.vstack(rows))
    (OUT/'check.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats)


if __name__ == '__main__':
    test()
