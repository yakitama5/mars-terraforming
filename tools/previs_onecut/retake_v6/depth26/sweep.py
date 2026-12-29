"""旧カメラで全対象コマの有限性・投影範囲・速度を検査。"""
import json
from time import perf_counter
import numpy as np
from solids import MASTER, OUT, depth


def sweep():
    rows = []
    for f in range(195, 698):
        row = json.loads((MASTER / 'frames' / f'{f:04}.json').read_text())
        start = perf_counter()
        z = depth(row)
        seconds = perf_counter()-start
        near, far = row['camera']['clip_m']
        valid = np.isfinite(z)
        assert np.all(z >= near) and np.all(z[valid] <= far)
        assert valid.any() and not valid.all()
        rows.append(dict(frame=f, coverage=float(valid.mean()), seconds=seconds))
    (OUT / 'sweep.json').write_text(json.dumps(rows, indent=2)+'\n')
    print('seconds p0/50/95/100', np.percentile([r['seconds'] for r in rows[1:]], [0, 50, 95, 100]))
    print('max coverage change', max(abs(np.diff([r['coverage'] for r in rows]))))


if __name__ == '__main__':
    sweep()
