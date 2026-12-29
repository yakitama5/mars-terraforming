"""原画を現在の v6 と同じ経路で現像し、C/01 と等倍・幅240pxで照合する。"""
from pathlib import Path
import re
import sys

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'master'), str(HERE.parent)]
from cladding32.run import frames
from timeline import OUT, BASE, get, read, sha, dump
import stock

cv2.setNumThreads(1)
REF = BASE/'assets/v4_retake_assets/scene01/final01'


def annotate(images, label):
    line = np.hstack(images)
    top = np.zeros((24, line.shape[1], 3), np.uint8)
    cv2.putText(top, label, (8, 17), cv2.FONT_HERSHEY_SIMPLEX, .46, (238, 238, 238), 1, cv2.LINE_AA)
    return np.vstack([top, line])


def compare(take, spec='picks'):
    assert re.fullmatch(r'cladding32[A-Z][0-9]*', take)
    folder = OUT/'cladding32'/take
    dest = folder/'inspection'
    dest.mkdir(exist_ok=True)
    box = {row[0]: row[1:] for row in read(folder/'bounds.json')}
    config, recipe = sha(folder/'settings.json'), sha(folder/'recipe.json')
    assert sha(folder/'camera.json') == sha(REF/'camera.json')
    assert sha(folder/'end_state.json') == sha(REF/'end_state.json')
    report, wide, detail = [], [], []
    for f in frames(spec):
        name = f'{f:04}.png'
        target = folder/'frames'/name
        receipt = read(target.with_suffix('.json'))
        previous = read(REF/'frames'/f'{f:04}.json')
        assert receipt['G'] == receipt['frame'] == f
        assert receipt['recipe'] == recipe and receipt['settings'] == config
        assert receipt['sha256'] == sha(target) and receipt['samples'] == previous['samples'] == 32
        assert previous['sha256'] == read(OUT/f'C/01/log/{f:04}.json')['input_hash']
        before = get(OUT/'C/01/plates'/name)
        after = stock.finish(get(target), 1, f)
        assert cv2.imwrite(str(dest/name), after)
        delta = cv2.absdiff(after, before)
        x0, y0, x1, y1 = box.get(f, (0., 720., 0., 720.))
        left = np.clip(round((x0+x1)/2) - 210, 0, 860)
        top = np.clip(round((y0+y1)/2) - 146, 0, 428)
        roi = np.s_[top:top+292, left:left+420]
        distant = delta.copy()
        distant[max(0,int(y0)-32):int(y1)+32, max(0,int(x0)-32):int(x1)+32] = 0
        row = dict(G=f, seconds=[previous['seconds'], receipt['seconds']],
                   bounds=box.get(f), crop=[left, top], mae=delta.mean(),
                   remote_max=distant.max(), remote_gt4=np.count_nonzero(distant.max(axis=2)>4))
        if f == 106:
            # 照りの中央と隣の金帯の固定矩形。白の量と高周波の変化を分ける。
            row['silver'] = []
            for image in (before, after):
                gray = cv2.cvtColor(image[452:506, 658:722], cv2.COLOR_BGR2GRAY)
                row['silver'].append(dict(mean=gray.mean(), peak=gray.max(),
                      white=int((gray >= 230).sum()), contrast=gray.std()))
            row['gold_mae'] = delta[515:558, 580:625].mean()
        report.append(row)
        label = f'G{f:03}    C/01    |    {take}'
        wide.append(annotate([cv2.resize(a, (240,135), interpolation=cv2.INTER_AREA)
                              for a in (before, after)], label))
        detail.append(annotate([before[roi], after[roi], cv2.convertScaleAbs(delta[roi], alpha=3.)],
                      f'{label}    |    abs x3    ({left}, {top})'))
    for filename, tiles in [('wide', wide), ('detail', detail)]:
        assert cv2.imwrite(str(dest/(filename+'.png')), np.vstack(tiles))
    dump(dest/'metrics.json', report)
    print(dest)


if __name__ == '__main__':
    compare(*sys.argv[1:])
