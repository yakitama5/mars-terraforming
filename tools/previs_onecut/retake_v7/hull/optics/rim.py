"""投影窓の外まで色差とつなぎを確認し、機体とその傍の星野を深度で分けて測る。"""
from pathlib import Path
import sys

import cv2
import numpy as np

from lightmeter import BASE, OUT, SELECTED, STAGE, center, rect, layers
from lightmeter import dump, get, read, sha, write, label, regions, stock


def contours(xywh, y, x):
    a, b, w, h = xywh
    return np.minimum(np.minimum(x-a, a+w-1-x), np.minimum(y-b, b+h-1-y))


def sample(a, b, region):
    delta = b[region].astype('f')-a[region]
    green = b[region].astype('f') @ np.array([-.5, 1., -.5], 'f')
    diff = delta @ np.array([-.5, 1., -.5], 'f')
    return dict(n=len(green), mean_bgr=delta.mean(axis=0).tolist(),
                achromatic=float(abs(delta).mean()), peak=int(abs(delta).max()),
                p99=float(np.percentile(abs(delta),99)),
                green=float(green.max()), chroma=float(diff.mean()),
                tint_peak=float(abs(diff).max()))


def perimeter(a, b, box):
    x, y, w, h = box
    section = np.s_[y-32:y+h+32, x-32:x+w+32]
    ring = contours(box, *np.ogrid[y-32:y+h+32, x-32:x+w+32])
    zones = dict(center=ring>=5, blend=(ring>0)&(ring<5), edge=ring==0,
                 halo=(ring<0)&(ring>-8), far=(ring<=-8))
    limits = {name: sample(a[section],b[section],mask) for name,mask in zones.items()}
    diff = b[section].astype('f')-a[section]
    sides = (diff[32,32:32+w]-diff[31,32:32+w],
             diff[-33,32:32+w]-diff[-32,32:32+w],
             diff[32:32+h,32]-diff[32:32+h,31],
             diff[32:32+h,-33]-diff[32:32+h,-32])
    # 各辺の法線方向の段差から原画の段差を差し引く。四辺を平均して相殺しない。
    means = [v.mean(axis=0).tolist() for v in sides]
    peak = int(max(abs(v).max() for v in sides))
    return dict(zones=limits, sides_bgr=means, seam=float(np.abs(means).max()), step=peak)


def isolate(a, b, f):
    ticket = OUT/f'Sensor01/native/{f:04}.json'
    assert sha(ticket.with_suffix('.exr')) == read(ticket)['exr']
    z = layers(ticket.with_suffix('.exr'))['ViewLayer.Depth.Z']
    crop = regions(f)['ship']
    # Z は機体が約 570～950m、火星が約 66000m、空が無限遠。縁の混合光を3px外す。
    body = cv2.dilate((z<2000).astype('B'), np.ones((3,3),'B'))[crop] > 0
    distance, radius = stock.skyplate.surface(1, f, 720, 1280)
    sky = (cv2.erode(z,np.ones((7,7),'B'))[crop] > 1.e9) & (distance[crop] < -.017*radius)
    assert not np.any(sky & body)
    result = dict(hull={}, sky={})
    for side, frame in [('before', a),('after',b)]:
        y = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype('f')
        grad = sum(cv2.Sobel(y,cv2.CV_32F,j,1-j,ksize=1)[crop]**2 for j in (0,1))
        lap = cv2.Laplacian(y,cv2.CV_32F)[crop]
        for key,mask in [('hull',body),('sky',sky)]:
            assert mask.sum() > 100, (f,key,int(mask.sum()))
            val = y[crop][mask]
            result[key][side] = dict(n=int(mask.sum()),mean=float(val.mean()),
                peak=float(val.max()), sharp=float(lap[mask].std()/np.sqrt(grad[mask].mean())))
    return result


def card(a,b,box,f):
    x, y, w, h = box
    crop = rect(center(f),74,43)
    # 画像に枠を描かず、差分表示の外縁だけに切り出し位置を示す。
    diff = np.clip(128+4*(b[crop].astype('f')-a[crop]),0,255).astype('B')
    i, j = x-crop[1].start, y-crop[0].start
    assert i>=10 and j>=10
    diff[:4, [i, i+w-1]] = diff[-4:, [i, i+w-1]] = (242,242,242)
    diff[[j,j+h-1],:4] = diff[[j,j+h-1],-4:] = (242,242,242)
    images = np.hstack((a[crop], b[crop], diff))
    return label(images,f'G{f}     Selected       /       Integral      /       delta x4')


def main(take):
    root = OUT/take
    assert root.parent == OUT
    qa = root / 'qa'
    items = read(root/'print/index.json')
    assert [r['G'] for r in items] == list(range(221,255))
    cards, stats = [], []
    for row in items:
        f = row['G']
        old, new = SELECTED/f'plates/{f:04}.png', root/f'print/plates/{f:04}.png'
        assert sha(old) == row['parent'] and sha(new) == row['sha256']
        a, b = get(old), get(new)
        before, after = BASE/STAGE[f]['input'], BASE/row['input']
        assert sha(before) == STAGE[f]['raw_sha256'] and sha(after) == row['raw_sha256']
        box = read(root/f'area/{f:04}.json')['xywh']
        raw = perimeter(get(before),get(after),box)
        final = perimeter(a,b,box)
        frame = dict(G=f,xywh=box,raw=raw,final=final)
        if 228 <= f <= 235:
            frame['depth'] = isolate(a,b,f)
        yy, xx = np.ogrid[:720,:1280]
        outside = contours(box,yy,xx) <= -8
        assert np.array_equal(a[outside], b[outside])
        frame['equal_outside'] = int(outside.sum())
        stats.append(frame)
        cards.append(card(a,b,box,f))
    cards.extend([np.zeros_like(cards[0]) for _ in range(2)])
    write(qa/'rim.png', np.vstack([np.hstack(chunk) for chunk in np.split(np.array(cards), 12)]))
    report = {}
    for key in ('raw','final'):
        numbers = [record[key] for record in stats]
        limits = dict(seam=max(r['seam'] for r in numbers), step=max(r['step'] for r in numbers))
        for name in numbers[0]['zones']:
            values = [r['zones'][name] for r in numbers]
            limits[name] = {k:max(abs(v[k]) for v in values)
                            for k in ('achromatic','p99','peak','green','chroma','tint_peak')}
        report[key] = limits
        print(key, 'seam', round(limits['seam'],3), 'step', limits['step'])
        for k,v in limits.items():
            if isinstance(v,dict):
                print(k, *(round(q,3) for q in v.values()))
    for layer in ('hull','sky'):
        for side in ('before','after'):
            a = [r['depth'][layer][side]['sharp'] for r in stats if 'depth' in r]
            print(layer,side,*np.round(a,3))
    dump(qa/'rim.json',dict(index=sha(root/'print/index.json'),script=sha(Path(__file__)),
         limits=report,records=stats))
    print('VERIFIED',len(stats),qa/'rim.png')


if __name__ == '__main__':
    main(sys.argv[1])
