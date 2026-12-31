"""上映版と全ての原画、効果音、旧版から引き継いだ領域を別の経路で検査。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import math
import subprocess

from schedule import (name, folder, inside, once, ROOT, OUT, FIRST, NEXT, START, TABLE,
                      BASELINE, UNITS, scope, baseline, scene_number)
from clock9 import (check, sha, load, sample, N, FPS, SPF, RATE, CHAPTERS, source,
                    FILM as ORIG, MUTE as OLD_MUTE, LIGHT as OLD_LIGHT)
from audit import inspect, decode, next_frame, psnr
from codec import FF, RGB
from foley import raw, tracks
from concert import MASTER, MUTE, LIGHT
from produce import record, codebook
import cv2 as cv
import numpy as np


def controls(edition):
    check(edition['revision']==2 and edition['edition']==baseline() and
          edition['reference']==BASELINE and edition['size']==[1280,720] and
          edition['frames']==N and edition['fps']==FPS and edition['chapters']==list(CHAPTERS),
          '上映版の基準')
    base=load(TABLE)
    changes=edition['old']
    check(set(map(int,changes))==set(range(FIRST,NEXT)),'第3章の36秒だけを修正')
    previous=set()
    receipts={}
    bases={}
    for g,(old,row) in enumerate(zip(base['order'],edition['order'],strict=True),1):
        check(row['pts']==(g-1)*512 and row['sample']==sample(g) and row['G']==g,g)
        check(row['sha256'] not in previous,f'原画重複 G{g}')
        previous.add(row['sha256'])
        path=inside(ROOT,row['image'])
        if not FIRST<=g<NEXT:
            check(all(row[k]==v for k,v in old.items()) and
                  path==source(g,OUT.parent/base['edition']/'plates'),f'元原画 G{g}')
            continue
        check((row['cut'],row['F'])==scene_number(g) and row['pattern']==13
              and row['sha256']!=old['sha256']==changes[str(g)],f'撮り直した原画 G{g}')
        roll=path.parent.parent
        if roll not in bases:
            check(roll==folder('Print',roll.name),roll)
            table=load(roll/'index.json')
            check(table['development']==codebook() and table['edition']==edition['edition'],
                  f'現像のコード・時計 {roll.name}')
            check(sha(roll/'index.json') in {i['sha256'] for i in edition['indices']},roll.name)
            bases[roll]={r['G']:r for r in table['frames']}
        check(path.name==f'{g}.png' and
              record(roll,g,1280,receipts,True)==bases[roll][g] and
              row['sha256']==bases[roll][g]['sha256'],f'現像票 G{g}')
    check(len(previous)==N,'上映コマ数')
    return dict(unchanged=N-(NEXT-FIRST),revised=NEXT-FIRST,
                exposures=sum(len(scope(g)) for g in range(FIRST,NEXT)),
                units={u.key:u.last-u.first+1 for u in UNITS},
                sets={r.relative_to(OUT).as_posix():d['samples'] for r,d in receipts.items()})


def level(x):
    return round(20.*math.log10(max(1.e-10,float(x))),4)


def sound(edition,film,reference):
    target=OUT.parent/load(TABLE)['foley'] if reference else folder('Sound',edition['sound'])
    master=target/'master.wav'
    check(sha(master)==edition['pcm'],'PCM と編集表の照合')
    book=load(target/'cues.json')
    wave=raw(master)
    check(wave.shape==(N*SPF,2) and np.isfinite(wave).all(),'PCMの長さ')
    keep=[tracks(wave[:sample(FIRST)]),tracks(wave[sample(NEXT):])]
    check(book['pcm']==sha(master),'音の票')
    if not reference:
        check(sha(target/'cues.json')==edition['cues'] and book['interval']==[FIRST,NEXT-1]
              and keep==book['unchanged'],'改訂しなかった音')
        old=raw(OUT.parent/load(TABLE)['foley']/'master.wav')
        check(keep==[tracks(old[:sample(FIRST)]),tracks(old[sample(NEXT):])],'改訂1との比較')
    audio=raw(film)
    check(len(wave)<=len(audio)<len(wave)+1024 and np.isfinite(audio).all(),'AAC展開')
    count=len(wave)
    tail=len(audio)-count
    audio=audio[:count]
    peak=np.abs(wave).max()
    encoded=np.abs(audio).max()
    check(peak<1. and encoded<1.,'ピーク超過')
    # 1秒ずつ、実際に符号化された音が最も強く相関する位置を両耳で調べる。
    rows=[]
    for g in range(1,N+1,30):
        start=sample(g)
        end=min(start+RATE,count)
        w,a=wave[start:end],audio[start:end]
        offsets=[]
        for ch in range(2):
            src=w[:,ch].copy()
            obs=a[:,ch].copy()
            signal=float(np.linalg.norm(src))
            if signal<.002:
                continue
            corr=cv.matchTemplate(obs.reshape(-1,1),src[SPF:-SPF].reshape(-1,1),cv.TM_CCORR_NORMED)
            k=int(np.argmax(corr))
            offsets.append([ch,k-SPF,round(float(corr[k,0]),6)])
        rows.append(dict(G=g,sync=offsets,peak=level(np.abs(a).max()),
                         rms=level(np.sqrt(np.mean(a*a)))))
    credible=[(abs(s),g['G'],c) for g in rows for c,s,r in g['sync'] if r>.8]
    check(credible and max(credible)[0]<SPF/2,'AAC同期のずれ')
    seams={}
    for g in (*START,1711,2011,2266,NEXT):
        a=sample(g)
        seams[g]=dict(jump=level(np.abs(wave[a]-wave[a-1]).max()),
                      local=level(np.abs(np.diff(wave[a-SPF:a+SPF],axis=0)).max()))
    return dict(samples=count,rate=RATE,channels=2,pcm=edition['pcm'],unchanged=keep,
                cues=len(book['insert']),peak_db=level(peak),aac_peak_db=level(encoded),padding=tail,
                aligned=len(credible),max_lag=max(credible)[0],seams=seams,seconds=rows)


def stream(proc,order):
    with proc.stdin as output:
        for g,row in enumerate(order,1):
            data=inside(ROOT,row['image']).read_bytes()
            check(sha256(data).hexdigest()==row['sha256'],f'原画再照合 G{g}')
            output.write(data)


def score(rows,key,begin,end):
    group=rows[begin-1:end-1]
    values=[r[key] for r in group]
    low=min(group,key=lambda r:r[key])
    high=max(group,key=lambda r:r[key])
    return dict(mean=round(float(np.mean(values)),4),min=low[key],min_G=low['G'],
                max=high[key],max_G=high['G'])


def images(order,film,light):
    """PNGを一枚ずつ非圧縮YUVにし、同じ上映Gの本編・軽量版を照合する。"""
    cmd=[*FF,'-threads','3','-framerate','30','-f','image2pipe','-c:v','png',
         '-i','pipe:0','-vf',RGB,'-pix_fmt','yuv420p','-f','rawvideo','pipe:1']
    seen=set()
    rows=[]
    with ExitStack() as stack:
        master=decode(stack,film)
        preview=decode(stack,light)
        worker=stack.enter_context(ThreadPoolExecutor(1))
        target=stack.enter_context(subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE))
        writing=worker.submit(stream,target,order)
        previous=None
        for g in range(1,N+1):
            if writing.done():
                writing.result()
            a,b,c=map(next_frame,(target,master,preview))
            digest=sha256(b).digest()
            check(digest not in seen,f'重複した上映画像 G{g}')
            seen.add(digest)
            y=b[:1280*720].reshape(720,1280)
            change=0. if previous is None else cv.mean(cv.absdiff(y,previous))[0]
            previous=y
            avg,spread=cv.meanStdDev(y)
            rows.append(dict(G=g,psnr=psnr(a,b),preview=psnr(a,c),Y=round(float(avg[0,0]),3),
                             sigma=round(float(spread[0,0]),3),diff=round(change,3)))
            if g%500==0:
                print('原画・本編・章付き版',g,flush=True)
        writing.result()
        for stream_ in (target,master,preview):
            check(not stream_.stdout.read(1) and stream_.wait()==0,'余分な映像・復号エラー')
    sections={}
    cuts=[1,FIRST,*START[1:],NEXT,N+1]
    for first,end in [(1,N+1),(FIRST,NEXT),*zip(cuts,cuts[1:])]:
        sections[f'{first}-{end-1}']={key:score(rows,key,first,end)
              for key in ['psnr','preview','Y','sigma','diff']}
    return dict(unique=len(seen),sections=sections,metrics=rows)


def edition_and_paths(show,reference):
    if reference:
        check(show=='ReferenceR1',show)
        edition=load(TABLE)
        for g,row in enumerate(edition['order'],1):
            row['image']=source(g,OUT.parent/edition['edition']/'plates').relative_to(ROOT).as_posix()
        return edition,[OUT.parent/'masterR1'/f for f in (ORIG,OLD_MUTE,OLD_LIGHT)]
    home=folder('Show',show)
    return load(home/'edit.json'),[home/k for k in (MASTER,MUTE,LIGHT)]


def audit(show,reference=False):
    edition,paths=edition_and_paths(show,reference)
    report=dict(movie=edition['movie'],reference=reference)
    if not reference:
        report.update(controls(edition))
    books=[inspect(p,N,j!=1,j==2) for j,p in enumerate(paths)]
    check({r['file']:r['sha256'] for r in books}==edition['movies'],'配布ファイル照合')
    check(books[0]['video']==books[1]['video'] and books[0]['audio']==books[2]['audio'],
          '本編と無音版の映像・章付き版の音声')
    report.update(files=books,sound=sound(edition,paths[0],reference))
    print('映像と音声の時計、色、符号化、録音',report['sound']['max_lag'],flush=True)
    report.update(images(edition['order'],paths[0],paths[2]))
    dest=folder('Check',show)
    once(dest/'reel.json',report)
    print(dest.name,report['sections'][f'1-{N}'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('show',type=name)
    p.add_argument('--reference',action='store_true')
    opt=p.parse_args()
    audit(opt.show,opt.reference)
