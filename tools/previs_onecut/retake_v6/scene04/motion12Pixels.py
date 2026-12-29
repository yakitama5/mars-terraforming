"""審査のF144・150の二領域の距離を、撮影済み1280x720原画で追試する。"""
from motion12Ready import BASE as ROOT,digest
from PIL import Image
import numpy as np,sys,json
def read(path):
    p=np.asarray(Image.open(path))[:,:,:3]
    assert p.shape==(720,1280,3)
    return p
def gap(p):
    u=p[275:380,800:983].astype('i')
    mask=np.pad(u[:,:,0]>u[:,:,2],1)
    clusters=[]
    for y,x in zip(*np.where(mask)):
        if not mask[y,x]:continue
        cluster=[(int(y),int(x))]
        mask[y,x]=False
        for j,i in cluster:
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    if mask[j+dy,i+dx]:
                        cluster.append((j+dy,i+dx))
                        mask[j+dy,i+dx]=False
        if len(cluster)>80:clusters.append(np.array(cluster))
    clusters.sort(key=len,reverse=True)
    result=dict(component_size=[len(c) for c in clusters],gap_px=None)
    if len(clusters)<2:return result
    def edge(c):
        m=np.zeros_like(mask)
        m[tuple(c.T)]=1
        d=np.minimum.reduce([np.roll(m,v,axis=i)for i in [0,1]for v in [-1,1]])
        return np.column_stack(np.where(m&~d))[:,::-1]+[799,274]
    a,b=[edge(c)for c in clusters[:2]]
    d=((a[:,None,:]-b[None,:,:])**2).sum(2)
    i,j=np.unravel_index(d.argmin(),d.shape)
    result.update(gap_px=float(np.sqrt(d[i,j])),edge=[a[i].tolist(),b[j].tolist()])
    return result
def measure(take):
    rows={}
    for path in sorted((ROOT/take/'frames').glob('*.png')):
        f=int(path.stem)
        if not(134<=f<=159 or f in (315,318,325)):continue
        p=read(path)
        if f<=159:row=gap(p)
        else:
            before=ROOT/'gesture08/frames'/path.name
            if not before.exists():continue
            diff=np.abs(read(before).astype(int)-p)[365:543,834:1000]
            row=dict(hand_rgb_ge12_vs_gesture08_pct=100.*float((diff.max(2)>=12).mean()))
        rows[f]=row
        print(take,f,row)
        row['sha256']=digest(path)
    assert rows
    dest=ROOT/'motion12'/('image_'+take+'.json')
    if dest.exists():assert json.loads(dest.read_text())==json.loads(json.dumps(rows))
    else:dest.write_text(json.dumps(rows,indent=2))
if __name__=='__main__':
    for name in sys.argv[1:]:measure(name)
