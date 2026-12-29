"""V7本編と無音版を同じH.264パケットで作り、音声と映像を最後まで読み直す。"""
from pathlib import Path
import argparse
import json
import subprocess
import sys

import cv2
import numpy as np

import edit
from edit import clk, tl, OUT, HEAD, FRAMES
import encode
import watch
import clockcheck

VIDEO = 'Dear_Mars_720p30_mb_v7.mp4'
FILM = 'Dear_Mars_720p30_mb_v7_sfx.mp4'
MIX = OUT/'sound/master.m4a'
HERE = Path(__file__).resolve().parent
N = clk.N

# 共通の検査で扱う境界はV7の上映時計。V6側のファイルは書き換えない。
watch.HEAD, watch.AFTER, watch.N = HEAD, FRAMES, N
cv2.setNumThreads(1)


def order(folder):
    rows = tl.read(folder/'order.json')
    assert len(rows)==N and len({r['source'] for r in rows})==N
    for row,item in zip(rows,edit.ORDER,strict=True):
        g = item['G']
        assert row['frame']==item['F'] and all(row[k]==v for k,v in item.items())
        assert row['source']==tl.sha(folder/f'plates/{g:04}.png')
        assert row['sample']==(g-1)*1600 and row['PTS']==(g-1)*512
    return rows


def mux(no_audio, mix, output):
    part = output.with_suffix('.writing.mp4')
    # 色域・タイムスケールを維持し、映像と音声はともにストリームコピーする。
    subprocess.run([*encode.VIDEO,'-y','-i',str(no_audio),'-i',str(mix),
                    '-map','0:v:0','-map','1:a:0','-c','copy','-map_metadata','-1','-movflags','+faststart',
                    *encode.TIMESCALE,str(part)],check=True)
    part.replace(output)


def publish(folder):
    data = tl.read(OUT/'sound/mix.json')
    assert data['aac_sha']==tl.sha(MIX)
    silent,film = folder/VIDEO,folder/FILM
    rows = order(folder)
    stamp = tl.sha(folder/'order.json')
    record = folder/'render.json'
    if not record.is_file():
        body = encode.render(folder/'plates',1,N,False,silent)
        tl.dump(record,dict(order=stamp,sha256=body['sha256'],video=body['video_payload'],
                            peak_mbit=body['peak_mbit'],ffmpeg=body['ffmpeg']))
    render = tl.read(record)
    assert render['order']==stamp and render['sha256']==tl.sha(silent)
    mux(silent,MIX,film)
    b = encode.inspect(film,N,False,True)
    assert b['video_payload']==render['video']
    clockcheck.run(film,N,folder/'clockcheck.json')
    p = tl.read(folder/'clockcheck.json')
    assert p['checks']['audio']['padding']==0 and p['diagnosis']['audio']['drift_samples']=='0'
    subprocess.run([sys.executable,'-B',str(HERE.parent/'sound/monitor.py'),str(film)],check=True)
    tl.dump(folder/'encoded.json',dict(sha256=b['sha256'],bytes=b['bytes'],video=b['video_payload'],
                audio=tl.sha(MIX),master=render['sha256'],order=stamp,streams=b['streams'],
                samples=p['checks']['audio']['decoded'],monitor=tl.read(OUT/'sound/monitor.json')))
    print('VERIFIED',film.name,b['sha256'],len(rows),flush=True)


def frames(folder):
    rows = order(folder)
    film = folder/FILM
    receipt = tl.read(folder/'encoded.json')
    assert receipt['sha256']==tl.sha(film) and receipt['order']==tl.sha(folder/'order.json')
    cuts = watch.yuv(folder,film,rows,1280,720)
    watch.rgb(folder,film,rows,1280,720)
    result = watch.diagnostics(folder,rows)
    assert len(cuts)==6 and len(result['boundaries'])==6
    assert len({row['yuv'] for row in rows})==N and len({row['rgb'] for row in rows})==N
    assert min(row['psnr'] for row in rows)>=40.
    tl.dump(folder/'frames.json',rows)
    tl.dump(folder/'qc.json',dict(**result,extracts=cuts,film=receipt['sha256'],decoded=N,frames=tl.sha(folder/'frames.json')))
    print('境界',[(d['first'],round(d['ratio'],3)) for d in result['boundaries']])
    print('最小PSNR',result['details']['psnr']['low'],'動きの要照合箇所',result['alerts'])


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('--mode',choices=['all','encode','decode'],default='all')
    args = p.parse_args()
    assert args.take.isidentifier()
    directory=OUT/'prints'/args.take
    if args.mode!='decode':
        publish(directory)
    if args.mode!='encode':
        frames(directory)
