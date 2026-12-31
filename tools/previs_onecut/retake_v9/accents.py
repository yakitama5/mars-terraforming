"""点火・接地の前後をV8上映版、V9本編、両版の復号音で同時に照合。"""
import argparse
import subprocess

import cv2 as cv
import numpy as np

from clock9 import (OUT, FILM, PRIOR, SPF, MARKS, EXTRA, prior, sample, timecode,
                    check, load, sha, save)
from codec import FF
from detail import caption, grid
from editor import PRIOR_KEY
from foley import raw
from synchrony import alignment

BEATS = [
    ('ignition', (240,302,736,414)), ('release', (224,260,800,450)),
    ('planting', (190,160,576,324)), ('press', (190,216,576,324)),
    ('visor', None), ('switch', None)]
SIDE, HEIGHT = 320,180
cv.setNumThreads(1)


def plates(path,g):
    cmd = [*FF,'-threads','3','-ss',f'{(g-2)/30:.9f}','-i',str(path),
           '-map','0:v:0','-frames:v','3','-vf',
           'scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24',
           '-filter_threads','2','-f','rawvideo','pipe:1']
    return np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(3,720,1280,3)


def graphic(first, now, name, offset):
    # 同じ拡大率。左端から6コマ後の縦線が当該Gの最初の標本。
    pane = np.full((HEIGHT+20,SIDE,3),(24,18,12),np.uint8)
    def line(x,top,bottom,color):
        cv.line(pane,(x,top),(x,bottom),color,1)
    def put(text,x,y):
        cv.putText(pane,text,(x,y),cv.FONT_HERSHEY_SIMPLEX,.41,(244,242,241),1,cv.LINE_AA)
    peak = max(float(np.abs(first).max()),float(np.abs(now).max()),1.e-6)
    for i in range(20):
        line(i*16,24,174,(58,48,41))
    put(name+'    -6f / +14f',8,16)
    for src,tag,y,ink in [(first,'V8',58,(194,169,143)),(now,'V9',134,(114,191,245))]:
        bins = src.reshape(SIDE,-1)
        upper = y-np.rint(bins.max(axis=1)*31/peak).astype(int)
        lower = y-np.rint(bins.min(axis=1)*31/peak).astype(int)
        for x in range(SIDE):
            line(x,upper[x],lower[x],ink)
        put(tag,4,y-19)
    line(96,24,174,(226,224,241))
    if offset is not None:
        x = 96+round(offset*16/SPF)
        line(x,24,174,(95,151,239))
        put('stress' if name!='ignition' else 'onset',max(1,x-14),194)
    return pane


def compare(home):
    movie = home/FILM
    folder = home/'review'
    sync = load(folder/'sync.json')
    check(sha(PRIOR)==PRIOR_KEY and sha(movie)==sync['sha256'],'比較元の同一性')
    v8,v9 = raw(PRIOR),raw(movie)
    check(len(v9)-len(v8)==EXTRA*SPF,'挿入標本数')
    rows,checks = [],[]
    words = {v['name']:v for v in sync['word_windows']}
    for name,box in [(k,None) for k in ('five','four','three','two','one')]+BEATS:
        g = MARKS[name] if name!='press' else 3709
        old = prior(g)
        check(g-old==EXTRA and g==sync['moments'][name]['G'],name)
        a,b = plates(PRIOR,old),plates(movie,g)
        if name=='ignition':
            def flame(frame):
                blue,_,red = cv.split(frame[353:562,267:934].astype('i'))
                return int(((red>205)&(red-blue>35)).sum())
            before,after = [list(map(flame,group)) for group in (a,b)]
            check(after[1]>5*after[0] and after[2]>4*after[0],'噴射の光')
        x,y,w,h = box or (0,0,1280,720)
        def roi(frame):
            return frame[y:y+h,x:x+w]
        def tile(frame,index,tag):
            out=cv.resize(roi(frame),(SIDE,HEIGHT),interpolation=cv.INTER_AREA)
            return caption(out,index,tag)
        t,u = sample(old),sample(g)
        first = v8[t-6*SPF:t+14*SPF]
        current = v9[u-6*SPF:u+14*SPF]
        check(first.shape==current.shape==(20*SPF,2) and np.isfinite(first).all() and np.isfinite(current).all(),name)
        corr = alignment(first,current,6*SPF)
        # 位置が同じ前後の原画と比べて、中央Gが一致するか調べる。
        difference = [float(np.mean(cv.absdiff(roi(a[1]),roi(pic)))) for pic in b]
        msg = dict(name=name,G=g,old_G=old,time=timecode(g),box=box,mean_absolute_error=difference,
                   decoded_v8_to_v9=corr)
        check(int(np.argmin(difference))==1 and difference[1]<3.,f'前後1コマとの取り違え {name}')
        if name=='ignition':
            msg.update(warm_pixels=[before,after],window=[267,353,934,562])
        offset = None
        if name in words:
            record=words[name]
            offset=(record['sample'] if name=='ignition' else record['accent'])-u
            msg.update(label_samples=offset)
        checks.append(msg)
        rows.append([tile(a[1],old,'V8')]+[tile(pic,g+i-1,'V9') for i,pic in enumerate(b)]
                    +[graphic(first,current,name,offset)])
        print(name,g,np.round(difference,3),round(corr['correlation'],6),corr['delay_samples'],flush=True)
    grid(folder/'countdown.png',rows[:5])
    grid(folder/'accents.png',rows[5:])
    save(folder/'accents.json',dict(old=PRIOR_KEY,sha256=sync['sha256'],events=checks))
    check(all(c['decoded_v8_to_v9']['delay_samples']==0 and
              c['decoded_v8_to_v9']['correlation']>.98 for c in checks),'V8復号音とのずれ')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('tag')
    compare(OUT/cli.parse_args().tag)
