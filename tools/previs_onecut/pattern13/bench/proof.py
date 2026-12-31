"""04〜07 仮撮影。原画の計測と、同じ30 fpsでの全コマ復号を分ける。"""
import argparse
from pathlib import Path
import re
import subprocess
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'retake_v9'))
from clock9 import OUT, check, frames, load, save, sha
from codec import FF, RGB, TAGS, SCALE, probe
from screen import reel, label

HOME = OUT / "Pattern13/Bench"


def inspect(take, g):
    meta = load(take/f'camera/{g}.json')
    src = take/f'raw/{g}.png'
    check(meta["G"] == g and meta["raw"] == sha(src), f'原画 G{g}')
    im = cv.imread(str(src))
    check(im is not None, str(src))
    return im, meta


def series(take, gs):
    metrics, last = [], None
    for g in gs:
        im, meta = inspect(take, g)
        h,w = im.shape[:2]
        # 画面の上半分で白熱の残りを調べる。蝋の白い頂部とガラスの照り返しは別に確認。
        central = im[:int(.534*h), int(.26*w):int(.73*w)]
        b, gr, r = cv.split(central)
        mask = (r > 231) & (gr > 170) & (b > 56)
        y = cv.cvtColor(im,cv.COLOR_BGR2GRAY)
        row = dict(G=g, seconds=meta['seconds'], luma=round(float(y.mean()),4),
                   lightAreaPx=int(mask.sum()), darkFraction=round(float((y<97).mean()),7),
                   diff=None if last is None else round(float(cv.absdiff(y,last).mean()),4))
        if 'glass' in meta['camera']:
            row['centre1280'] = meta['camera']['glass']
        metrics.append(row)
        last = y
    return metrics


def sheet(takes, gs, path, width, cols):
    rows = []
    for g in gs:
        for t in takes:
            im, meta = inspect(t, g)
            check(width <= im.shape[1], '入力の画寸を超える一覧画像')
            im = cv.resize(im, (width,width*9//16), interpolation=cv.INTER_AREA)
            foot = label(np.zeros((19,width,3),np.uint8),f'G{g}   {t.name}   {meta["seconds"]} s')
            rows.append(np.vstack((im,foot)))
    while len(rows)%cols:
        rows.append(np.zeros_like(rows[0]))
    stack = np.vstack([np.hstack(rows[i:i+cols]) for i in range(0,len(rows),cols)])
    check(cv.imwrite(str(path), stack), str(path))


def movie(take, gs):
    check(gs == list(range(gs[0],gs[-1]+1)), "連番で指定")
    name = f'G{gs[0]}-{gs[-1]}'
    path = take / f'{name}.mp4'
    if not path.exists():
        temp = path.with_suffix(".writing.mp4")
        subprocess.run([*FF, '-y', '-framerate','30','-start_number',str(gs[0]), '-i',
                        str(take/'raw/%04d.png'), '-vframes', str(len(gs)), '-an','-vf',RGB,
                        '-c:v','libx264','-crf','11','-preset','fast','-threads','4','-g','30',
                        '-movflags','+faststart',*TAGS,*SCALE,str(temp)],check=True)
        temp.replace(path)
    width = load(take/'take.json')['width']
    video, = probe(path, "-show_streams")['streams']
    color = dict(color_range='tv',color_space='bt709',color_primaries='bt709',
                 color_transfer='iec61966-2-1',pix_fmt='yuv420p',width=width,height=width*9//16)
    check(all(video[k]==v for k,v in color.items()), '色・解像度')
    reel(path, gs[0],len(gs),live=True, columns=6, step=8, size=240)
    return path


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('exposures')
    cli.add_argument('--before', nargs='*', default=[])
    cli.add_argument('--width', type=int,default=240)
    cli.add_argument('--cols',type=int,default=4)
    cli.add_argument('--movie', action='store_true')
    args = cli.parse_args()
    names = args.before + [args.take]
    check(all(re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', name) for name in names), 'テイク名')
    takes = [HOME/name for name in names]
    gs = frames(args.exposures, 1600, 2050)
    run = f'{gs[0]}-{gs[-1]}'
    out = takes[-1]
    metrics = {t.name:series(t,gs) for t in takes}
    kind = 'movie' if args.movie else 'compare'
    save(out/f'metrics-{kind}-{run}.json',metrics)
    for name, rows in metrics.items():
        print(name,'mean seconds',np.mean([r['seconds'] for r in rows]),
              'min light',min(rows,key=lambda item:item['lightAreaPx']))
    if args.movie:
        print(movie(out, gs))
    else:
        sheet(takes, gs, out/f'compare-{run}.png',args.width,args.cols)


if __name__ == '__main__':
    main()
