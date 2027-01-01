"""完成MP4を双方向に追い、画の飛びや局所的な瞬きの再試写位置を上映Gで記録する。"""
from collections import deque
from pathlib import Path
import argparse
import subprocess

import cv2 as cv
import numpy as np

from movie_review import Reel
from schedule import once, START, NEXT, DISSOLVE, OBJECTIVE
from clock9 import check, sha
from codec import FF

W,H=512,288
SCALE=1280./W
Y,X=np.mgrid[:H,:W].astype('f')
XY=np.dstack((X,Y))
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)


def source(reel):
    # 頭出しせずMP4から一続きに復号する。上映番号は1始まり。
    vf=f'scale={W}:{H}:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=area,format=bgr24'
    command=[*FF,'-threads','3','-i',str(reel.movie),'-map','0:v:0','-fps_mode','passthrough',
             '-filter_threads','2','-vf',vf,'-f','rawvideo','-']
    with subprocess.Popen(command,stdout=subprocess.PIPE) as p:
        for g in range(reel.first,reel.last+1):
            data=p.stdout.read(W*H*3)
            check(len(data)==W*H*3,f'G{g} 復号の不足')
            yield np.frombuffer(data,'uint8').reshape(H,W,3)
        check(not p.stdout.read(1) and p.wait()==0,'余分な復号・エラー')


def rounded(x):
    return round(float(x),5)


def peak(change):
    # 画面を16×9に分ける。1タイルは上映80 px四方。
    boxes=cv.resize(change,(16,9),interpolation=cv.INTER_AREA)
    idx=int(boxes.argmax())
    return rounded(boxes.flat[idx]),[40+80*(idx%16),40+80*(idx//16)]


def warp(image,flow,reverse):
    # 一つ前または後の画をいまの画へ対応させる。
    # 往路と復路が合わない領域は前景が背景を隠した可能性があり、別に数える。
    here=XY+flow
    inside=(here[:,:,0]>1)&(here[:,:,0]<W-2)&(here[:,:,1]>1)&(here[:,:,1]<H-2)
    def remap(pic):
        return cv.remap(pic,here,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    err=flow+remap(reverse)
    speed=cv.magnitude(flow[:,:,0],flow[:,:,1])
    stable=inside&(cv.magnitude(err[:,:,0],err[:,:,1])<.91+.143*speed)
    return remap(image),speed,stable


def analysis(first,frames):
    previous=None
    pairs=deque(maxlen=2)
    out=[]
    estimator=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    estimator.setFinestScale(1)
    for g,frame in enumerate(frames,first):
        gray=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
        if previous is not None:
            f=estimator.calc(previous,gray,None)
            b=estimator.calc(gray,previous,None)
            check(np.isfinite(f).all() and np.isfinite(b).all(),f'G{g} 追跡値')
            aligned,speed,ok=warp(previous,b,f)
            rem=cv.absdiff(aligned,gray).astype('f')
            diff=cv.absdiff(gray,previous)
            mean,p90=np.percentile(speed,(50.,90.))*SCALE
            residual=rem*ok
            hot,center=peak(residual)
            row=dict(G=g,luma=rounded(gray.mean()),level=rounded(gray.mean()-previous.mean()),
                     change=rounded(diff.mean()),median_px=rounded(mean),fast_px=rounded(p90),
                     residual=rounded(rem[ok].mean()) if np.any(ok) else None,
                     lost=rounded(1.-ok.mean()),tile=hot,xy=center)
            if pairs:
                # 在来の粒状感と物体の移動を分けるため、中間コマを両側から予測する。
                past,back,known=pairs[-1]
                future,_,keep=warp(gray,f,b)
                good=known&keep
                acc=f+back
                jerk=cv.magnitude(acc[:,:,0],acc[:,:,1])*SCALE
                # 往復で同符号に外れる光量だけを残す。持続する明滅と一瞬の閃光を区別。
                before=previous.astype('f')-past
                after=previous.astype('f')-future
                flash=np.minimum(np.abs(before),np.abs(after))*(before*after>.0)
                amount,point=peak(flash*good)
                out[-1].update(next_valid=rounded(good.mean()),flash=rounded((flash*good).mean()),
                    flash_tile=amount,flash_xy=point,
                    accel_px=rounded(np.percentile(jerk[good],90.)) if np.any(good) else None)
            pairs.append((aligned,b,ok))
            out.append(row)
        if (g-first+1)%300==0:
            print('動き',g,flush=True)
        previous=gray
    return out


def notes(rows):
    check(len(rows)>=3,'4コマ以上必要')
    maxima={}
    for metric,floor in [('change',.5),('residual',.43),('flash_tile',1.45),
                         ('flash',.18),('accel_px',.419),('fast_px',.834),('lost',.015)]:
        seq=np.array([r.get(metric) if r.get(metric) is not None else np.nan for r in rows],'f')
        picks=[]
        for i,r in enumerate(rows):
            if not np.isfinite(seq[i]):
                continue
            around=np.r_[seq[max(0,i-6):i],seq[i+1:i+7]]
            valid=around[np.isfinite(around)]
            if len(valid)<2:
                continue
            value=rounded(seq[i])
            score=rounded((value+floor)/(np.median(valid)+floor))
            picks.append(dict(G=r['G'],value=value,relative=score))
        def sparse(key):
            result=[]
            for entry in sorted(picks,key=lambda x:-x[key]):
                if all(abs(entry['G']-x['G'])>=6 for x in result):
                    result.append(entry)
                    if len(result)==8:
                        break
            return result
        maxima[metric]=dict(maximum=sparse('value'),local=sparse('relative'))
    marks=sorted(set((DISSOLVE,OBJECTIVE+1,*START,NEXT)))
    return dict(boundaries=[r for r in rows if any(abs(g-r['G'])<=2 for g in marks)],
                still=[r['G'] for r in rows if r['change']<.1],peaks=maxima)


def test():
    """6 pxの等速移動、同じ画の反復と1コマの局所的な明滅。すべて人工のテスト用配列。"""
    rng=np.random.default_rng(113)
    scene=rng.integers(36,193,(H,W+96),dtype=np.uint8)
    scene=cv.GaussianBlur(scene,(0,0),1.03)
    frames=[cv.cvtColor(scene[:,i*6:i*6+W],cv.COLOR_GRAY2BGR) for i in range(14)]
    frames[6][96:128,192:224]+=61
    frames[10]=frames[9].copy()
    data=analysis(1,frames)
    result=notes(data)
    check(result['still']==[11] and abs(data[0]['median_px']-15.)<.31,'等速と停止')
    top=result['peaks']['flash_tile']['maximum'][0]
    check(top['G']==7 and data[5]['flash_xy']==[520,280] and top['value']>27.,'一瞬の局所的な閃光')
    return dict(speed=data[0]['median_px'],repeat=11,flash=top)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('first',type=int)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    verify=test()
    reel=Reel(args.movie,args.first,motion_preview=True)
    records=analysis(args.first,source(reel))
    result=notes(records)
    once(args.output,dict(first=reel.first,last=reel.last,movie=reel.signature,width=reel.width,
                          code=sha(Path(__file__)),test=verify,rows=records,**result))
    print(len(records),'組',len(result['still']),'静止候補',verify)
