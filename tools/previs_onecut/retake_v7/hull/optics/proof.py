"""既存の採用原画と同じ光学処理で面積積分を試写し、全区間の変化を測る。"""
from pathlib import Path
import sys

import cv2
import numpy as np

from lightmeter import BASE, OUT, HULL, SELECTED, STAGE, S1
from lightmeter import dump, read, sha, write, get, label, stock, hardware, metrics, rect
from develop import OLD, original


def stock_frame(f):
    if f in STAGE:
        path = SELECTED / f'plates/{f:04}.png'
        assert sha(path) == STAGE[f]['sha256']
        return path
    path = OLD / f'plates/{f:04}.png'
    assert sha(path) == original()[f-1]['source']
    return path


def develop(root, f, recipe):
    t = root / f'frames/{f:04}.json'
    data = read(t)
    raw = t.with_suffix('.png')
    info = root / f'area/{f:04}.json'
    area = read(info)
    assert data['motion_blur'] and data['samples'] == 32 and data['recipe'] == recipe
    assert data['area'] == sha(info) and data['sha256'] == sha(raw)
    assert area['factor'] == 16 and area['samples'] == 48 and area['minimum'] == 12
    assert area['sha256'] == sha(info.with_suffix('.exr'))
    assert data['G'] == f == area['G']
    x, y, w, h = area['xywh']
    bb = np.array(S1[f]['bounds'])*[1280,720] - [x,y]
    assert np.all(bb[0] >= [6,6]) and np.all(bb[1] <= [w-6,h-6])
    used = STAGE[f]
    parent = get(stock_frame(f))
    agx = get(raw)
    exposed = stock.finish(agx, 1, f)
    # 同じ時刻の採用版の暗部、火星、星を保持。面積計算窓からのにじみだけ周囲8pxに残す。
    yy, xx = np.ogrid[:720, :1280]
    border = np.maximum(np.maximum(x-xx,xx+1-x-w),np.maximum(y-yy,yy+1-y-h))
    alpha = np.clip(1.-border/8.,0.,1.).astype('f')
    weight = (alpha**2*(3.-2.*alpha))[:,:,None]
    pixels = np.rint(parent + (exposed.astype('f')-parent)*weight).astype('B')
    assert pixels.shape == (720,1280,3) and np.array_equal(parent[border>=8], pixels[border>=8])
    target = root / f'print/plates/{f:04}.png'
    write(target, pixels)
    delta = cv2.absdiff(parent, pixels)
    v6 = cv2.absdiff(get(OLD / f'plates/{f:04}.png'), pixels)
    row = dict(used, take=root.name, input=raw, raw=sha(t), raw_sha256=sha(raw),
               sha256=sha(target), peak=int(v6.max()), changed=int((v6.max(axis=2) > 3).sum()),
               mae=float(v6.mean()), seconds=data['seconds']+area['seconds'], area=sha(info),
               parent=used['sha256'], parent_key=used['take'])
    summary = dict(G=f, xywh=area['xywh'], weight=area['weight'], mae=float(delta.mean()),
                   changed=int((delta.max(axis=2)>2).sum()), peak=int(delta.max()),
                   affected=int((border<8).sum()), raw=metrics(agx,f))
    return row, summary


def stats(rows):
    report = {}
    for side in ('before','after'):
        result = {}
        for subject in ('ship','near','sky','mars'):
            series = np.array([r[side][subject]['sharp'] for r in rows])
            increments = np.diff(series)
            worst = int(np.argmax(abs(increments)))+1
            flip = next(i for i,r in enumerate(rows) if r['G']==231)
            result[subject] = dict(crossover=series[flip-1:flip+1].tolist(),
                    jump231=float(increments[flip-1]), maxjump=float(abs(increments[worst-1])),
                    worst=rows[worst]['G'], total_variation=float(abs(increments).sum()),
                    rms_second=float(np.mean(np.diff(series,n=2)**2)**.5))
        report[side] = result
    return report


def montage(root):
    pairs, joins, metrics0 = [], [], []
    previous = None
    for f in range(218,258):
        a = get(stock_frame(f))
        b = get(root / f'print/plates/{f:04}.png') if 221 <= f <= 254 else a
        row = dict(G=f, before=metrics(a,f), after=metrics(b,f))
        if previous:
            row['activity'] = [float(cv2.absdiff(prev, im).mean()) for prev, im in zip(previous, (a,b))]
        previous = (a,b)
        metrics0.append(row)
        if 226 <= f <= 237 or f in (*range(219,225), *range(252,258)):
            target = pairs if 226 <= f <= 237 else joins
            look = rect([440, 454], 75, 34)
            patch = np.hstack((a[look], b[look]))
            scale = cv2.resize(patch, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
            target.append(label(scale, f'G{f}     Selected    /    {root.name}      2x'))
    for title, values in [('crossover', pairs), ('joins', joins)]:
        write(root / f'qa/{title}.png', np.hstack(np.split(np.vstack(values), 2)))
    return dict(samples=metrics0, findings=stats(metrics0))


def trial(take):
    root = OUT / take
    assert root.parent == OUT
    settings = read(root/'settings.json')
    frames = settings['frames']
    assert settings['camera'] == sha(HULL/'camera.json') == sha(root/'camera.json')
    assert settings['reference'] == sha(HULL/'recipe.json')
    assert all(sha(BASE/key)==ref for key,ref in settings['scripts'].items())
    assert settings['shutter'] == .5 and frames == list(range(221,255))
    exposures = [(mode,f) for f in frames for mode in ('area','frames')]
    readings = hardware(root,'exposure',exposures)
    prints, totals = [], []
    recipe = sha(root / 'settings.json')
    for f in frames:
        row, evidence = develop(root,f,recipe)
        prints.append(row)
        totals.append(evidence)
    assert len({r['sha256'] for r in prints}) == len(frames)
    dump(root/'print/index.json', prints)
    summary = montage(root)
    dump(root/'qa/report.json', dict(recipe=recipe, selected=sha(SELECTED/'index.json'),
         index=sha(root/'print/index.json'), program=sha(Path(__file__)), logs=readings,
         developed=totals, **summary))
    print('VERIFIED', len(prints), root/'qa/crossover.png')
    for side, stats0 in summary['findings'].items():
        print(side, stats0['ship'])


if __name__ == '__main__':
    trial(sys.argv[1])
