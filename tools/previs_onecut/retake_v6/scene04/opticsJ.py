"""I06j の再投影。BlenderのBVHだけ使い、画素の色は計算しない。単位mm。"""
from pathlib import Path
import sys,json,numpy as np
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'
cam=json.loads((ROOT/'night10/lamp/0120.json').read_text())['macro']
s,c=np.sin(np.deg2rad(38)),np.cos(np.deg2rad(38))
Q=np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]])
origin=np.array([-718.,620.,1057.])
def unit(a):
    return a/np.linalg.norm(a,axis=-1,keepdims=True)
view=unit(np.subtract(cam['target'],cam['local']))
right=unit(np.cross(view,[0.,0.,1.]))
up=np.cross(right,view)
camera=Vector((np.array(cam['local'])*1000.-origin)@Q)
def direction(x,y):
    return Vector(unit((cam['lens']*(1280/36)*view+(x-640)*right+(360-y)*up)@Q))
def trace(tree,eye,d):
    stack=[]
    start=eye
    for _ in range(24):
        pt,n,face,r=tree.ray_cast(start,d,2000.)
        if pt is None:break
        dist=(pt-eye).dot(d)
        stack.append((face,dist,n.dot(d)))
        start=pt+d*.00024
    return stack

def check(name):
    file=ROOT/name
    mesh=np.load(file/'assembly.npz')
    p=mesh['0p']
    mask=mesh['0m']!=0
    ids=np.flatnonzero(mask)
    t=mesh['0t'][mask][:,::-1]
    tree=BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
    print(name)
    output={}
    for label,x,y in [('arrow',395,160),('lip',738,236),('stripe',563,210)]:
        cnt=Counter()
        smallest=999.
        tight=0
        worst=None
        for i in np.arange(-6,6.01,.25):
            for j in np.arange(-6,6.01,.25):
                hits=trace(tree,camera,direction(x+i,y+j))
                cnt[len(hits)]+=1
                if len(hits)>2:
                    width=min(b[1]-a[1] for a,b in zip(hits,hits[2:]))
                    tight+=width<1.
                    if width<smallest:
                        smallest=width
                        worst=[x+i,y+j,[[int(ids[k]),r,n]for k,r,n in hits]]
        center=[[[int(ids[k]),r,n]for k,r,n in trace(tree,camera,direction(x+shift,y+shift))]for shift in (0.,.5)]
        output[label]=dict(x=x,y=y,pixel_steps=.25,rays=sum(cnt.values()),counts=dict(cnt),triples_lt_1mm=tight,worst=worst,center=center)
        print(label,cnt,tight,round(smallest,5),[[h[0]for h in row]for row in center])
    loc=(p@Q+origin)
    center=np.array([-517.,626.,1075.])
    along=(loc-center)@unit([342.,490.,1088.]-center)
    output['green_source_margin_mm']=-along[t].max()
    print('margin',output['green_source_margin_mm'])
    if name=='fit49':return output
    props=np.load(file/'normals.npz')
    normal=props['normal']
    roll=props['Rolled edge']
    coat=props['Milk glass']
    a,b,c=p[t].transpose(1,0,2)
    n=unit(np.cross(b-a,c-a))
    cosines=np.sum(n[:,None]*normal[t],2)
    output['vertices']=dict(min_normal_dot=float(cosines.min()),inverted=int(np.sum(cosines<0)),
        roll=int(np.sum(roll>.5)),milk=int(np.sum(coat>.5)),min_milk=float(coat.min()),max_milk=float(coat.max()))
    core=(coat[t].max(1)==0)&(roll[t].max(1)==0)
    seam=(roll[t].min(1)>.85)
    for zone,ok in [('green',core),('roll',seam),('milk',coat[t].min(1)>.99),('all',np.ones(len(t),bool))]:
        idx=np.flatnonzero(ok)
        lengths=[]
        to_milk=0
        missing=0
        for k in idx:
            start=Vector((a[k]+b[k]+c[k])/3.)
            d=Vector(-n[k])
            pt,n2,f,r=tree.ray_cast(start+d*.0006,d,400.)
            if pt is None or n2.dot(d)<0:
                missing+=1
                continue
            lengths.append(r+.0006)
            if coat[t[f]].mean()>.5:to_milk+=1
        perc=np.percentile(lengths,[0,1,50,99,100]).tolist()
        output[zone]=dict(rays=len(idx),missing=missing,milk_exit=to_milk,mm=perc,over18=int((np.array(lengths)>18).sum()))
        print(zone,output[zone])
    # 単純なSnell屈折＋吸収。乳白BSDF、光源・絞り・散乱・反射を含まない。
    for label,x,y in [('arrow',395,160),('lip',738,236),('stripe',563,210),('crown',470,101)]:
        d=direction(x+.5,y+.5)
        pt,n,k,r=tree.ray_cast(camera,d)
        if pt is None:continue
        q=-n.dot(d)
        ratio=1./1.517
        refr=(d*ratio+n*(ratio*q-np.sqrt(1.-ratio*ratio*(1.-q*q)))).normalized()
        edge=tree.ray_cast(pt+refr*.0006,refr)
        if edge[0] is None:continue
        path=edge[3]+.0006
        cos2=edge[1].dot(refr)
        hit=t[edge[2]]
        output.setdefault(label,dict(x=x,y=y))['snell']=dict(path_mm=path,first_roll=float(roll[t[k]].mean()),first_coat=float(coat[t[k]].mean()),
            last_roll=float(roll[hit].mean()),last_coat=float(coat[hit].mean()),tir=bool(cos2<np.sqrt(1.-ratio**2)),
            volume_only=np.exp(-.852*path*(1.-np.array([.042,.813,.443]))).tolist())
        print(label,output[label]['snell'])
    return output

if __name__=='__main__':
    name=sys.argv[-1]
    assert name in [f'fit{n}' for n in range(53,60)]
    report={k:check(k)for k in ['fit49',name]}
    (ROOT/name/'optics.json').write_text(json.dumps(report,indent=2))
