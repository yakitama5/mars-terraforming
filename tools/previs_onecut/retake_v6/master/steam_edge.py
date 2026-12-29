"""右側の水蒸気。目視領域で細部と大きな陰影を分け、前後コマの動きも測る。"""
from timeline import *
import numpy as np
def evaluate(old,new):
    folder=OUT/f'scene05/{new}'
    parts={};panels=[]
    for f,y in [(478,180),(505,286)]:
        patches=[]
        rec={}
        for name,k in [(old,f),(new,f),(new,f+1)]:
            p=OUT/f'scene05/{name}/frames/{k:04}.png'
            if k!=f and not p.exists():continue
            r=read(p.with_suffix('.json'))
            assert sha(p)==r['sha256']
            clock=[r[a] for a in ('G','seed','shutter','camera','mode','size','samples','volume')]+[r['vfx']['quench']]
            if name==old:fixed=clock
            elif k==f:assert fixed==clock
            image=get(p)
            assert image.shape==(480,854,3)
            roi=image[y:y+90,554:854]
            patches.append(roi)
            l=roi@np.array([.0722,.7152,.2126])
            g=lambda s:cv2.GaussianBlur(l,(0,0),s)
            b=g(2.1);c=g(9.);d=g(28.)
            rec[name+str(k)]=dict(sha=sha(p),percentiles=np.percentile(l,[2,10,50,90,98]).tolist(),
               horizontal=np.diff(l,axis=1).std(),fine=(l-b).std(),medium=(b-c).std(),broad=(c-d).std())
        panels.append(np.hstack(patches))
        comp=[float(cv2.absdiff(a,b).mean())for a,b in zip(patches,patches[1:])]
        parts[f]=dict(regions=rec,mae=comp)
        print(f,comp,[[round(float(j[key]),3)for key in ('horizontal','medium','broad')]for j in rec.values()])
    qa=folder/'qa';qa.mkdir(exist_ok=True)
    dump(qa/'steam_edge.json',parts)
    if len(set(p.shape for p in panels))==1:assert cv2.imwrite(str(qa/'steam_edge.png'),np.vstack(panels))
if __name__=='__main__':evaluate(*sys.argv[1:])
