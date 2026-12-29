"""試写室の比較用コピー。元の尺のV6と、点火と月面をV7に合わせた2面映像。"""
from pathlib import Path
from fractions import Fraction
import argparse
import hashlib
import sys
import subprocess

import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'finish'))
import master as deliver
import edit
from edit import OUT, OLD, clk, tl
from master import watch, encode, FILM, VIDEO

OLD_MOVIE=OLD/'master/Dear_Mars_720p30_mb_v6_sfx.mp4'
OLD_SHA='2870bfd8af186ac30c526440a12eecf391a5a8c803426f364523d2b3043f702f'
LIB=OUT/'reference'
REFERENCE='Dear_Mars_V6_reference.mp4'
PAIR='Dear_Mars_V6_V7.mp4'
PREVIEW='Dear_Mars_v7_preview.mp4'
PROXY=LIB/REFERENCE
START=[*encode.VIDEO,'-y','-threads','3']
FLAGS=['-c:v','libx264','-preset','medium','-threads:v','5','-crf','15','-profile:v','high','-level:v','4.2',
       '-g','60','-pix_fmt','yuv420p',*encode.FLAGS,'-c:a','copy','-map_metadata','-1','-movflags','+faststart',
       *encode.TIMESCALE]


# V6側は再生位置を合わせるため、時刻や色指定を持たないYUVのバイト列で受け取る。
# 2枚の入力の前提を揃え、横並びの出力にも同じ伝達特性を明記する。
TAGS='setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709'
PAIR_FILTER=(f'[0:v]{TAGS},scale=960:540:flags=lanczos,setsar=1[old];'
             '[1:v]scale=960:540:flags=lanczos,setsar=1[new];'
             f'[old][new]hstack=inputs=2:shortest=1,{TAGS}[v]')


def hash_audio(path):
    args=[*START,'-i',str(path),'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-']
    return subprocess.check_output(args).decode().strip().split('=')[1]


def verify(path,width,n,audio):
    probe=encode.probe(path,'-show_streams','-select_streams','v:0','-show_entries','frame=pts')
    v,=probe['streams']
    assert v['width']==width and v['height']==540 and v['codec_name']=='h264'
    assert v['time_base']=='1/15360' and v['duration_ts']==n*512 and v['start_pts']==0
    assert encode.COLOR.items()<=v.items() and v['sample_aspect_ratio']=='1:1'
    assert [r['pts'] for r in probe['frames']]==list(range(0,n*512,512))
    a=encode.probe(path,'-show_streams','-select_streams','a:0')['streams'][0]
    assert a['start_pts']==0 and a['duration_ts']*Fraction(a['time_base'])==Fraction(n,30)
    audio_id=hash_audio(path)
    assert audio_id==hash_audio(audio)
    return dict(file=path.name,width=width,height=540,frames=n,video_sha=tl.sha(path),
                audio=audio_id,source=tl.sha(audio),bytes=path.stat().st_size)


def proxy():
    LIB.mkdir(parents=True,exist_ok=True)
    assert tl.sha(OLD_MOVIE)==OLD_SHA
    temp=PROXY.with_suffix('.part.mp4')
    if not PROXY.exists():
        subprocess.run([*START,'-i',str(OLD_MOVIE),'-map','0:v:0','-map','0:a:0',
                        '-vf','scale=960:540:flags=lanczos,setsar=1',*FLAGS,str(temp)],check=True)
        temp.replace(PROXY)
    result=verify(PROXY,960,3456,OLD_MOVIE)
    tl.dump(PROXY.with_suffix('.json'),result)
    print(result,flush=True)


def paired(take):
    assert take.isidentifier()
    folder=OUT/'prints'/take
    original=folder/FILM
    dst=folder/PAIR
    assert tl.sha(OLD_MOVIE)==OLD_SHA
    assert tl.sha(original)==tl.read(folder/'encoded.json')['sha256']
    temp=dst.with_suffix('.part.mp4')
    cmd=[*START,'-f','rawvideo','-pix_fmt','yuv420p','-video_size','1280x720','-framerate','30','-i','-',
         '-threads','3','-i',str(original),'-filter_complex_threads','2','-filter_complex',PAIR_FILTER,
         '-map','[v]','-map','1:a:0',*FLAGS,str(temp)]
    left=[clk.v6(g) for g in range(1,clk.N+1)]
    assert left==sorted(left) and left[-1]==3456
    assert left[2053-1]==2008 and left[2179-1]==2134 and left[2281-1]==2537
    if not dst.exists():
        for path in (OLD_MOVIE,original):
            v=encode.probe(path,'-show_streams','-select_streams','v:0')['streams'][0]
            assert encode.COLOR.items()<=v.items() and v['pix_fmt']=='yuv420p'
        source=watch.frames(OLD_MOVIE,1280,720,3456)
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            current=0
            for old in left:
                while current<old:
                    current+=1
                    raw=next(source)
                    assert watch.digest(raw)==edit.ORIGIN[current-1]['yuv']
                proc.stdin.write(raw)
            assert next(source,None) is None
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError('比較用の変換に失敗')
        temp.replace(dst)
    result=verify(dst,1920,clk.N,original)
    # 2面の左右とも本編の同じコマが入っているか、全コマを低周波の輝度で照合する。
    checks=[]
    for g,raw in enumerate(watch.frames(dst,1920,540,clk.N),1):
        ref_a=edit.PREVIOUS/f'decoded/{left[g-1]:04}.png'
        ref_b=folder/f'decoded/{g:04}.png'
        tv=np.frombuffer(raw,np.uint8,count=1920*540).reshape(540,1920)
        compare=[]
        for part,ref in zip([tv[:,:960],tv[:,960:]],[ref_a,ref_b]):
            y=cv2.transform(tl.get(ref),np.array([[.0722,.7152,.2126]],'f'))
            orig=cv2.resize(y,(96,54),interpolation=cv2.INTER_AREA)
            final=(cv2.resize(part,(96,54),interpolation=cv2.INTER_AREA).astype('f')-16)*(255/219)
            compare.append(float(np.abs(orig-final).mean()))
        checks.append(compare)
    result['max_luma_mae']=np.amax(checks,axis=0).tolist()
    assert max(result['max_luma_mae'])<3.,result
    tl.dump(dst.with_suffix('.json'),dict(result,left=left,checks=checks))
    print(result,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--take')
    args=cli.parse_args()
    paired(args.take) if args.take else proxy()
