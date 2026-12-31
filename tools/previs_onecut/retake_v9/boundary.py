"""41秒と85秒の各24コマ。撮影座標とは別に、復号した月の地形と雲を追跡する。"""
import argparse
import math
import subprocess

import numpy as np
import cv2 as cv

from clock9 import (OUT,OLD,CUT,LAST,PRIOR,LIGHT,FILM,prior,source,check,load,save,sha)
from codec import FF
from editor import PRIOR_KEY

cv.setNumThreads(1)
GATES=(CUT,LAST)


def known(g):
    path=OLD/f"landscape/shore/{g:04}.json"
    return load(path)["disk"]


def grab(movie,origin):
    # G は先頭を1とする。両側12枚を正確なPTSから復号する。
    n=24
    cmd=[*FF,"-threads","4","-ss",f"{(origin-12)/30:.9f}","-i",str(movie),
         "-map","0:v:0","-frames:v",str(n),"-vf","scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=gray",
         "-fps_mode","passthrough","-filter_threads","2","-f","rawvideo","pipe:1"]
    return np.frombuffer(subprocess.check_output(cmd),dtype=np.uint8).reshape(n,720,1280)


def texture(a):
    return cv.GaussianBlur(a,(5,5),.93).astype("f")/255.


def lunar(frame,base,seed):
    # 旧1230の海・クレーター・輪郭を基準にした6変数のアフィン登録。
    # 初期値は投影位置のみ。回転と縮尺のずれ・露出は画像から推定する。
    left,top=340,46
    h,w=582,590
    ref=texture(base[top:top+h,left:left+w])
    body=texture(frame[top:top+h,left:left+w])
    z=np.array(known(1230)[:2])-.5-[left,top]
    spot=np.array(seed[:2])-.5-[left,top]
    k=seed[2]/known(1230)[2]
    start=np.array([[k,0.,spot[0]-k*z[0]],[0.,k,spot[1]-k*z[1]]],"f")
    yy,xx=np.ogrid[:h,:w]
    mask=(np.hypot(xx-spot[0],yy-spot[1])<seed[2]+5.).astype("uint8")*255
    score,m=cv.findTransformECC(ref,body,start,cv.MOTION_AFFINE,(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,28,1.e-6),mask,5)
    mid=m[:,:2]@z+m[:,2]+[left+.5,top+.5]
    r=math.sqrt(np.linalg.det(m[:,:2]))*known(1230)[2]
    spin=math.degrees(math.atan2(m[1,0]-m[0,1],m[0,0]+m[1,1]))
    y,x=np.ogrid[:720,:1280]
    inside=(x+.5-mid[0])**2+(y+.5-mid[1])**2 < (.9*r)**2
    return dict(center=mid.tolist(),diameter=2*r,roll_deg=spin,correlation=float(score),
                exposure=float(frame[inside].mean()),lens=list(seed),
                center_error=float(np.linalg.norm(mid-seed[:2])),diameter_error=abs(2*r-2*seed[2]))


def clouds(a,b):
    # 月、索とフレーム周縁を除外し、左右に分けて疎な雲の動きを測る。
    def view(f):
        return np.clip(cv.GaussianBlur(f,(7,7),1.37).astype("f")*2.7,0.,255.).astype("uint8")
    i,j=view(a),view(b)
    opts=dict(winSize=(49,49),maxLevel=3,criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,28,.01))
    vx=[]
    for x in (207,947):
        yx=np.mgrid[50:680:23,x:x+144:18]
        p=np.ascontiguousarray(yx[::-1].reshape(2,-1).T,"f")
        f,active,re=cv.calcOpticalFlowPyrLK(i,j,p,None,**opts)
        back,valid,_=cv.calcOpticalFlowPyrLK(j,i,f,None,**opts)
        ok=(active[:,0]>0)&(valid[:,0]>0)&(np.linalg.norm(p-back,axis=1)<.96)&(re[:,0]<24.)
        dist=f[ok]-p[ok]
        check(len(dist)>35,("雲の対応点不足",len(dist)))
        vx.append(dict(flow=np.median(dist,axis=0).astype(float).tolist(),matches=int(len(dist))))
    return vx


def measure(seq,cut,take,ref):
    rows=[]
    for i,frame in enumerate(seq):
        g=cut-11+i
        mapped=prior(g)
        disk=known(mapped) if mapped else load(take/f'camera/{g}.json')['camera']['disk']
        item=lunar(frame,ref,disk)
        if i:
            last=rows[-1]
            dv=np.subtract(item['center'],last['center']).tolist()+[item['diameter']-last['diameter']]
            item.update(velocity=dv,clouds=clouds(seq[i-1],frame),
                       exposure_step=item['exposure']-last['exposure'],spin_step=item['roll_deg']-last['roll_deg'],
                       frame_step=float(cv.absdiff(frame,seq[i-1]).mean()))
        rows.append(dict(G=g,**item))
    return rows


def stats(rows):
    b=rows[12]
    velocity=np.array([r['velocity'] for r in rows[1:]])
    jerk=velocity[11]-.5*(velocity[10]+velocity[12])
    flow=np.array([[v['flow'] for v in r['clouds']] for r in rows[1:]])
    c=flow[11]-.5*(flow[10]+flow[12])
    return dict(G=b['G'],center=b['center'],diameter=b['diameter'],velocity=b['velocity'],
                before=velocity[10].tolist(),after=velocity[12].tolist(),deviation=jerk.tolist(),
                roll=b['spin_step'],brightness=b['exposure_step'],flows=flow[11].tolist(),change=c.tolist(),
                min_correlation=min(r["correlation"] for r in rows),max_error=max(r["center_error"] for r in rows),
                max_diam_error=max(r["diameter_error"] for r in rows),max_abs_roll=max(abs(r["roll_deg"]) for r in rows),
                max_speed=velocity[:,2].max().item(),min_speed=velocity[:,2].min().item())


def spot(first, shots, dest):
    """第4稿で指摘のあった月面の白斑。V8と各境界を同一倍率で比べる。"""
    boxes, results = [], []
    for name,g,seq in [("V8",CUT,first),*shots]:
        tiles = []
        for i in range(10,14):
            a,b = [image[328:418,503:623] for image in (seq[i],first[i])]
            tile = np.zeros((204,240),dtype="uint8")
            tile[:180] = cv.resize(a,(240,180),interpolation=cv.INTER_CUBIC)
            center = float(a[37:54,52:69].mean())
            score = float(cv.matchTemplate(a,b,cv.TM_CCOEFF_NORMED)[0,0])
            label = f"{name} G{g-11+i}    Y {center:.1f}"
            cv.putText(tile,label,(4,197),cv.FONT_HERSHEY_SIMPLEX,.49,231,1,cv.LINE_AA)
            tiles.append(tile)
            results.append(dict(source=name,G=g-11+i,mean=center,correlation=score,
                                difference=float(cv.absdiff(a,b).mean())))
        boxes.append(np.hstack(tiles))
    dest.parent.mkdir(exist_ok=True,parents=True)
    check(cv.imwrite(str(dest),np.vstack(boxes)),dest)
    return results


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("--take",default="PlateR3")
    cli.add_argument("--edition",default="PrintR3")
    cli.add_argument("--movie",choices=["master","preview"])
    args=cli.parse_args()
    check(sha(PRIOR)==PRIOR_KEY,"比較元のV8")
    folder=OUT/args.tag
    movie=folder/(LIGHT if args.movie=="preview" else FILM)
    take=OUT/args.take
    first=grab(PRIOR,CUT)
    ref=first[11]
    basis=measure_v8(first,ref)
    result=dict(reference=PRIOR_KEY,sha256=sha(movie) if args.movie else None,v8=basis,joins=[])
    crops=[]
    for cut in GATES:
        if args.movie:
            seq=grab(movie,cut)
        else:
            seq=[cv.imread(str(source(g,OUT/args.edition/"plates")),0) for g in range(cut-11,cut+13)]
        crops.append(('V9',cut,seq))
        rows=measure(seq,cut,take,ref)
        summary=stats(rows)
        print(cut,summary,flush=True)
        result["joins"].append(dict(cut=cut,rows=rows,summary=summary))
    name = args.movie or "original"
    result["spot"] = spot(first,crops,folder/"review"/f"spot_{name}.png")
    save(folder/"review"/f"joins_{name}.json",result)
    for pair in result['joins']:
        v=pair['summary']
        check(v["max_speed"]<0. and max(abs(n) for n in v['deviation'])<.34,"月の引き")
        check(abs(v["roll"])<.056 and abs(v["brightness"])<2.2,"月の向きか露出")
        check(np.max(np.abs(v['change']))<.94,"雲の急変")


def measure_v8(seq,ref):
    rows=[]
    for i,frame in enumerate(seq):
        g=CUT-11+i
        r=lunar(frame,ref,known(g))
        if i:
            r['clouds']=clouds(seq[i-1],frame)
        rows.append(dict(G=g,**r))
    return rows


if __name__=="__main__":
    main()
