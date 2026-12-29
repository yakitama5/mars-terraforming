"""同一の窓・照明・製図用具を確認してからSupport02の現像済み原画と比較する。"""
from pathlib import Path
import json
import sys
import cv2
import numpy as np

from run import PROOF, SHOTS, STORE, receipt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from develop import ROOT, develop, sha, read, audit
from review import panel


def main():
    assert read(STORE/'rig.json') == receipt()
    geometry = {r['frame']: r['geometry'] for r in read(PROOF/'arm.json') if 'geometry' in r}
    automatic = {r['frame']: r for r in read(PROOF/'automatic.json')}
    poses = {r['frame']: r for r in read(PROOF/'contacts.json')}
    dest = STORE/'plates'
    dest.mkdir(exist_ok=True)
    panels, summary = [], []
    for f in SHOTS:
        filename = f'{f:04}.png'
        new, info = develop(STORE, f)
        record = info['input'].with_suffix('.json')
        audit.check(record)
        row = read(record)
        old = read(ROOT/'Support02/frames'/record.name)
        assert all(row[key] == old[key] for key in ('camera', 'lights', 'assembly_clock'))
        current = row['knuckle40']['sha256']
        # 自動スレッドで組み直すと両袖の頂点順も撮影と一致する。
        assert row['knuckle40'] == automatic[f], f
        assert all(current[k] == geometry[f]['sha256'][k] for k in ('body', 'pen', 'rule'))
        assert row['knuckle40']['linen'] == geometry[f]['linen']
        assert row['knuckle40']['contacts']['band'] == geometry[f]['contacts']['band']
        assert all(current[k] == old['knuckle40']['sha256'][k] for k in ('pen', 'rule', 'band'))
        matte = STORE/f'mattes/{f:04}.npz'
        assert sha(matte) == row['foreground']['sha256']
        d = row['knuckle40']['contacts']['chin']['after']
        assert abs(min(v[0] for v in poses[f]['gaps'].values())-d) < .02
        if (dest/filename).exists():
            assert np.array_equal(new, cv2.imread(str(dest/filename)))
        else:
            assert cv2.imwrite(str(dest/filename), new)
        before = cv2.imread(str(ROOT/'plates'/filename))
        assert new.shape == before.shape == (720, 1280, 3)
        x, y = np.rint(poses[f]['tip']['Hand']['uv']).astype(int)
        left = np.clip(x-139, 0, 1280-296)
        top = np.clip(y-153, 0, 720-236)
        pair = []
        for image, name in ((before, 'Support02'), (new, 'Cradle01')):
            crop = image[top:top+236, left:left+296]
            enlarged = cv2.resize(crop, (444, 354), interpolation=cv2.INTER_LANCZOS4)
            pair.append(panel(enlarged, f'{name}   G{1384+f}   F{f:03}', name=='Cradle01'))
        panels.append(np.hstack(pair))
        summary.append(dict(frame=f, G=1384+f, chin_mm=d, sleeve_mm=row['knuckle40']['linen']['gap_mm'],
                            original=sha(ROOT/'plates'/filename), plate=sha(dest/filename),
                            matte_sha256=sha(matte), capture_sha256=sha(record)))
    assert cv2.imwrite(str(STORE/'comparison.png'), np.vstack(panels))
    (STORE/'comparison.json').write_text(json.dumps(summary, indent=2)+'\n')
    print('VERIFIED', len(summary), STORE/'comparison.png')


if __name__ == '__main__':
    main()
