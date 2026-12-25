"""元の瞳のUVを追いかけ、角膜で白くなる画素の数と視線を確認する。"""
import json
import sys
import subprocess
import numpy as np
from encode import command, OUT


def sample(frame,xy):
    h,w=frame.shape[:2]
    x,y=round(xy[0]*w),round(xy[1]*h)
    r=max(3,round(h*.0083))
    window=frame[y-r:y+r,x-r:x+r]
    if window.shape[:2]!=(2*r,2*r):
        raise ValueError((x,y))
    lum=window@np.array([.2126,.7152,.0722])
    q=[round(float(v),2) for v in np.quantile(lum,[0,.25,.5,.9,1])]
    stats=dict(x=x,y=y,r=r,levels=q,over200=int((lum>=200).sum()),
               over230=int((lum>=230).sum()),median_chroma=int(np.median(window[:,:,0])-float(np.median(window[:,:,2]))))
    return stats,frame[y-3*r:y+3*r,x-5*r:x+5*r].copy()


def review(name):
    folder=OUT/name
    conf=json.loads((folder/'settings.json').read_text())
    w,h=conf['size']
    rows=[]
    regions=[]
    for f in sorted(folder.glob('0???.json')):
        n=int(f.stem)
        if not 91<=n<=245:
            continue
        record=json.loads(f.read_text())
        framing=record['hidden']['framing']
        xy=framing['eye_xy']
        data=subprocess.check_output(command('-i',f.with_suffix('.png'),'-frames:v','1',
                                 '-pix_fmt','rgb24','-f','rawvideo','-'))
        result,crop=sample(np.frombuffer(data,'u1').reshape(h,w,3),xy)
        rows.append(dict(frame=n,**framing,**result))
        regions.append(crop)
    if conf['mode']!='keys':
        freq=2 if conf['mode']=='preview' else 1
        if [r['frame'] for r in rows]!=list(range(91,246,freq)):
            raise ValueError('追跡が欠けている')
    top=max(rows,key=lambda k:k['levels'][-1])
    scene=[r for r in rows if 105<=r['frame']<=170]
    summary=dict(samples=len(rows),peak=top,moon_gap_px=min((r['gap_px'] for r in scene),default=None),
                 center115=next((r['moon'] for r in scene if r['frame']==115),None),
                 over200=sum(r['over200'] for r in rows),
                 over230=sum(r['over230'] for r in rows))
    print(summary)
    (folder/'eye_track.json').write_text(json.dumps(dict(**summary,rows=rows),indent=2))
    h,w,_=regions[0].shape
    for n in range(0,len(rows),36):
        group=regions[n:n+36]
        path=folder/('eyes_%04d.png'%rows[n]['frame'])
        tile='scale=200:120,tile=6x%d:padding=1'%((len(group)+5)//6)
        subprocess.run(command('-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-i','-',
                    '-vf',tile,'-frames:v','1',path),input=np.stack(group).tobytes(),check=True)


if __name__=='__main__':
    review(sys.argv[1])
