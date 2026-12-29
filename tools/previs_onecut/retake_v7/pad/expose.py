"""発射原板を V7 の露光時計で現像。水膜、噴射、遮蔽を同じサブコマで積分する。"""
from pathlib import Path
import argparse
import sys
import time
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import clock7 as show
sys.path.insert(0, str(show.BASE/'retake_v6/master'))
import timeline as tl
import stock
import ascent
from plume27 import volume, shutter, mantle, ember

shutter.clock.camera = show.camera
cv2.setNumThreads(1)


def spark(a, z, cam, v, travel):
    weight = 1.-ascent.smooth(a+show.DELAY, 252., 292.)
    if weight <= 0:
        return None, dict(count=0, flux=0.)
    rgb, stats = ember.arclight(a, z, cam, v, travel)
    if rgb is not None:
        rgb *= weight
    return rgb, dict(stats, gain=weight)


volume.arclight = spark


def composite(before, after, w):
    if w <= 0:
        return before
    if w >= 1:
        return after
    rgb = stock.LIGHT[before]*(1.-w)+stock.LIGHT[after]*w
    return np.rint(stock.kit.display(rgb, stock.kit.VIEW)*255.).clip(0,255).astype('u1')


def develop(take, f, more):
    p = f+show.OFFSET
    a = f-show.DELAY
    src = take/f'frames/{p:04}.png'
    row = tl.read(src.with_suffix('.json'))
    s = row['screening']
    assert s['frame']==f and s['G']==1933+f and s['simulation']==p
    assert s['projected']==show.camera(a)
    assert row['sha256']==tl.sha(src) and row['frame']==p
    assert abs(row['sim'][0]-ascent.height(p))<1.e-5
    assert abs(s['pressure']['pressure']-shutter.clock.thrust(a))<1.e-6
    stock_image = stock.finish(tl.get(src),5,p)
    w = ascent.smooth(f,96.,113.)
    if w < 1.:
        assert show.camera(a)==f
        ref = show.OLD/f'C/01/plates/{1933+f:04}.png'
        stock_image = composite(tl.get(ref),stock_image,w)
    report = dict(F=f, G=f+show.HEAD[4], raw=src, input_sha=row['sha256'], p=p, sim=row['sim'],
                  a=a, camera=show.camera(a), image_weight=w, ice=s['ice'], thrust=s['pressure']['pressure'])
    if a<=shutter.clock.IGNITION:
        return stock_image, report
    (rays, cam, z), travel, count = shutter.shoot(row,1280,720,a,more,threads=4)
    rays = mantle.combine(stock_image,rays,row['sim'][0])
    # 白熱部のレンズ散乱は煙を撮る前に止める。実際のノズルの放射は奥に残す。
    scatter = 1.-ascent.smooth(f,281.,304.)
    rays[:,:,6] *= scatter
    dst, stats = volume.expose(stock_image,rays,z,cam,a,travel=travel)
    if f>=show.SMOKE[0]:
        assert stats['embers']['count']==0 and stats['peak_jet']==0.
    report.update(subframes=count, atmosphere=stats, scatter=scatter)
    return dst, report


def process(take, spec, wait=0.):
    assert take.isidentifier()
    folder = show.OUT/'pad'/take
    dest = folder/'prints'
    dest.mkdir(parents=True,exist_ok=True)
    more = np.load(folder/'manifolds.npy',mmap_mode='r')
    for token in spec.split(','):
        a, b = map(int, (token.split('..')+[token])[:2])
        assert 96<=a<=b<show.SMOKE[1]
        for f in range(a,b+1):
            dst = dest/f'{f:04}.png'
            log = dst.with_suffix('.json')
            raw = folder/f'frames/{f+show.OFFSET:04}.json'
            if log.is_file():
                saved = tl.read(log)
                assert saved['recipe']==tl.sha(__file__) and saved['sha256']==tl.sha(dst)
                assert saved['record']==tl.sha(raw)
                continue
            start = time.monotonic()
            while not raw.is_file() and wait and time.monotonic()-start<wait:
                time.sleep(6.)
            if not raw.is_file():
                raise FileNotFoundError(raw)
            start = time.monotonic()
            plate, report = develop(folder,f,more)
            assert cv2.imwrite(str(dst),plate,[cv2.IMWRITE_PNG_COMPRESSION,2])
            elapsed = time.monotonic()-start
            tl.dump(log,dict(report, sha256=tl.sha(dst), recipe=tl.sha(__file__),
                             record=tl.sha(raw), seconds=elapsed))
            print(take,f,round(elapsed,2),report.get('subframes',0),report['ice'],flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('spec')
    cli.add_argument('--wait', type=float, default=0.)
    process(**vars(cli.parse_args()))
