"""斜線に沿って草、毛、足の面までの前後関係を測る。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_j import *
import blade_probe
from collections import Counter
def run():
    blade_probe.out=OUT
    blade_probe.stage()
    head=sc.objects[FUR].parent
    names=[head.name,FUR,'Ankle wool','Wool undercoat']
    for name in names:sc.objects[name].hide_viewport=False
    prepare()
    settime(541)
    cam=c.read(BASE/'cast07/frames/0541.json')['camera']
    m=np.asarray(cam['camera_world'])
    scale=cam['lens_mm']*854/36
    # 上下の斜線とその間、下端の細線。各行の前後の層を独立に追う。
    lines=[(463,181,560,126),(463,234,560,173),(463,207,560,149),(409,344,451,298)]
    scenes=[]
    for keep in [False,True]:
        data=[]
        tri=[]
        keys=[]
        inst=[]
        types=[]
        count=0
        for label,p,t in blade_probe.batches(graph):
            if (label in [*names,underfur.COVER])!=keep:continue
            q=(p-m[:3,3])@m[:3,:3]
            uv=q[:,:2]/np.maximum(-q[:,2:],.001)*scale*[1,-1]+[427,240]
            touch=(uv[:,0]>365)&(uv[:,0]<620)&(uv[:,1]>70)&(uv[:,1]<400)&(q[:,2]<-.01)
            if not touch.any():continue
            ids=np.flatnonzero(touch[t].any(1))
            tt=t[ids]
            idx,remap=np.unique(tt,return_inverse=True)
            data.append(q[idx]);tri.append(remap.reshape(-1,3)+count)
            count+=len(idx)
            if label not in types:types.append(label)
            keys.append(np.column_stack((np.full(len(ids),types.index(label),int),ids)))
        scenes.append((BVHTree.FromPolygons(np.concatenate(data).tolist(),np.concatenate(tri).tolist(),all_triangles=True),np.concatenate(keys),types))
    rows=[]
    for x0,y0,x1,y1 in lines:
        hits=[]
        for x in range(x0,x1):
            y=y0+(y1-y0)*(x-x0)/(x1-x0)
            for j in [-1.,0.,1.]:
                direct=[(x-427)/scale,(240-y-j)/scale,-1.]
                track=[]
                for tree,keys,types in scenes:
                    _,_,i,d=tree.ray_cast([0,0,0],direct)
                    if i is not None:
                        k,h=keys[i]
                        track.append((float(d),types[k],int(h)))
                if track:hits.append(dict(x=x,y=y+j,layers=sorted(track)))
        first=Counter(r['layers'][0][1] for r in hits)
        print(x0,y0,first,flush=True)
        rows.append(dict(start=[x0,y0],end=[x1,y1],first=first,detail=hits))
    c.write(OUT/'ankle.json',rows)
if __name__=='__main__':run()
