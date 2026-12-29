"""既存組み立ての三角形を再測定。lampローカル座標のみ鏡映を戻す。"""
from sections import ROOT,np,json
from islands04 import components
from fitting import Patches
import sys

def facets(p,t,m):
    a,b,c=p[t].transpose((1,0,2))
    cross=np.cross(b-a,c-a)
    area=np.linalg.norm(cross,axis=1)*.5
    normal=cross/np.maximum(2*area[:,None],1.e-14)
    size=p.shape[0]
    v=t.ravel()
    w=np.roll(t,-1,axis=1).ravel()
    ids=np.minimum(v,w)*size+np.maximum(v,w)
    sort=np.argsort(ids)
    keep=np.flatnonzero(np.diff(ids[sort])==0)
    h,k=sort[keep],sort[keep+1]
    i,j=h//3,k//3
    dot=np.sum(normal[i]*normal[j],axis=1)
    bad=np.flatnonzero(dot<-.86)
    pairs=[]
    for idx in bad:
        x,y=i[idx],j[idx]
        pairs.append(dict(i=int(x),j=int(y),dot=float(dot[idx]),areas=[float(area[x]),float(area[y])],
                          tags=[int(m[x]),int(m[y])],center=p[t[x]].mean(0).tolist()))
    degree=np.unique(ids,return_counts=True)[1]
    volume=np.sum(np.sum((a-p[t[0,0]])*cross,axis=1))/6.
    g=Patches(t,np.arange(len(t)))
    points=np.ascontiguousarray(p*.001)
    g.update(points)
    return dict(count=len(t),open_edges=int((degree==1).sum()),multiple=int((degree>2).sum()),
                winding=int((v[h]==v[k]).sum()),collapsed=int((area<1.e-9).sum()),min_area_mm2=float(area.min()),
                min_dot=float(dot.min()),flips=len(bad),flip_list=pairs,volume_mm3=float(volume),self_mm=g.gap(g,True))

def run(name):
    folder=ROOT/name
    assembly=np.load(folder/'assembly.npz')
    desk=np.load(folder/'layout.npz')
    check={}
    def inspect(key,p,t,m):
        for idx,(mask,use) in enumerate(components(p,t)):
            group=key+str(idx)
            rec=check[group]=facets(p,t[use],m[use])
            print(name,group,' '.join(str(round(rec[k],5))for k in ('count','open_edges','multiple','winding','collapsed','min_area_mm2','min_dot','flips','volume_mm3','self_mm')))
    for i,label in enumerate(('Lamp','Edison','Pivot','Bulb','Tungsten','Spring','Wires','Seat','FeedA','FeedB')):
        if f'{i}p'not in assembly:continue
        p=assembly[f'{i}p'].astype(float)
        inspect(label,p[:,[1,0,2]],assembly[f'{i}t'].astype(int),assembly[f'{i}m'])
    t=desk['compass_tri'].astype(int)
    inspect('Compass',desk['compass'].astype(float)*1000,t,np.zeros(len(t)))
    (ROOT/'mechanics').mkdir(exist_ok=True)
    (ROOT/'mechanics'/f'{name}.json').write_text(json.dumps(check,indent=2))
if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
