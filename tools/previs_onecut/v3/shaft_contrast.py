"""復号映像と原画から、握りや胴体を避けた槍の前後の見え方を調べる。"""
import json
import sys
import subprocess
import numpy as np
from encode import command, digest, OUT
from exposure_track import markers


def sample(im, xy):
    c=np.clip(xy,0,np.array(im.shape[::-1])-1.001)
    index=c.astype(int)
    (x,y),(a,b)=index.T,(c-index).T
    return (1-b)*((1-a)*im[y,x]+a*im[y,x+1])+b*((1-a)*im[y+1,x]+a*im[y+1,x+1])


def profile(im, start, end):
    # 影、明るい縁、ブラーの混在を許すため、中心から幅1画素の帯の標本を使う。
    direction=end-start
    n=max(4,round(np.linalg.norm(direction)))
    across=direction[::-1]*[1.,-1.]/np.linalg.norm(direction)
    p=np.linspace(start,end,n)
    def off(r):
        return sample(im,p+across*r)
    body=.5*off(0)+.25*(off(-.6)+off(.6))
    gap=max(3.,4*im.shape[1]/1280)
    sky=off(-gap)
    field=off(gap)
    diff=np.abs(body-.5*(sky+field))
    same_side=np.sign(body-sky)==np.sign(body-field)
    return dict(n=n,mean=float(diff.mean()),mid=float(np.median(diff)),
                p80=float(np.quantile(diff,.8)),distinct_fraction=float((same_side & (diff>=6)).mean()))


def analyze(im, row, i):
    m=markers(row,i)
    tip,butt=[m[k]*np.array(im.shape[::-1])/[1280,720] for k in ('tip','butt')]
    def line(u,v):
        return profile(im,tip+(butt-tip)*u,tip+(butt-tip)*v)
    # 両手持ちは後端が胴の陰のため穂先側。片手は腕にかかりにくい両端を別々に記録。
    parts=[line(.045,.375 if i==0 else .30)]
    if i:
        parts.append(line(.71,.95))
    return dict(frame=row['frame'],actor='ABC'[i],sections=parts,
                best_median=max(v['mid'] for v in parts),length_px=float(np.linalg.norm(tip-butt)))


def frames(folder,w,h,step,keys):
    if keys:
        for f in range(658,719):
            path=folder/f'{f:04d}.png'
            if path.exists():
                if digest(path)!=json.loads(path.with_suffix('.json').read_text())['sha256']:
                    raise ValueError(path)
                data=subprocess.check_output(command('-i',path,'-pix_fmt','gray','-f','rawvideo','-'))
                yield f,np.frombuffer(data,np.uint8).reshape(h,w)
    else:
        movie=OUT/(folder.name+'.mp4')
        if json.loads((folder/'motion_metrics.json').read_text())['sha256']!=digest(movie):
            raise ValueError(movie)
        start=(657+step-1)//step
        stream=subprocess.check_output(command('-i',movie,'-vf',f'trim=start_frame={start}',
              '-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','-'))
        for f,im in zip(range(1+start*step,719,step),np.frombuffer(stream,np.uint8).reshape(-1,h,w),strict=True):
            yield f,im


def main(folder):
    settings=json.loads((folder/'settings.json').read_text())
    step=2 if settings['mode']=='preview' else 1
    keys=settings['mode']=='keys'
    poses=json.loads((folder/'camera.json').read_text())['rows']
    all_rows=[analyze(im,poses[f-1],i) for f,im in frames(folder,*settings['size'],step,keys) for i in range(3)]
    result=[]
    for name in 'ABC':
        for lo,hi in ((658,664),(665,718)):
            group=[r for r in all_rows if r['actor']==name and lo<=r['frame']<=hi]
            if not group:
                continue
            values=[r['best_median'] for r in group]
            item=dict(actor=name,interval=[lo,hi],count=len(values),
                  median=float(np.median(values)),lowest=sorted((r['best_median'],r['frame']) for r in group)[:4])
            result.append(item)
            print(name,lo,round(item['median'],1),[(round(v,1),t) for v,t in item['lowest']])
    note='軸中央と両脇の輝度差の絶対値の中央値。片手持ちは前後の大きい方。草・砂塵・衣服を含むため、低い時刻も必ず原画で確認。'
    (folder/'shaft_contrast.json').write_text(json.dumps(dict(source='PNG' if keys else 'MP4',metric=note,
        summary=result,samples=all_rows),ensure_ascii=False,indent=2,allow_nan=False))


if __name__=='__main__':
    main(OUT/sys.argv[1])
