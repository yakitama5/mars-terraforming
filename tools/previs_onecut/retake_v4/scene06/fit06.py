"""原メッシュの自己交差と手袋形状の折返しを分け、局所的な変形で直す。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from clothcheck06 import segment
from movement06 import *
from mitt06 import gloves,cage,pole,glove
def problems(q,tr):
    b=exact_bvh(q,tr)
    pairs=np.array(b.overlap(b),'i')
    if not len(pairs):return np.empty((0,6),int)
    ij=pairs[pairs[:,0]<pairs[:,1]];a,c=tr[ij].transpose(1,0,2)
    m=(a[:,:,None]!=c[:,None,:]).all((1,2))
    a=a[m];c=c[m]
    v=segment(q[a],q[c])[0]|segment(q[c],q[a])[0]
    return np.c_[a[v],c[v]]
def solve(q,tr,edges,labels,s):
    from collections import Counter
    u,v=np.concatenate([edges,edges[:,::-1]],axis=0).T
    n=np.maximum(1,np.bincount(u,minlength=len(q)))[:,None]
    z=q.copy()
    for j in range(61):
        broken=problems(z,tr)
        if not len(broken):break
        if j in [0,15,60]:print('STEP bad',s,j,len(broken),Counter(labels[broken].ravel().tolist()).most_common(4),flush=True)
        region=np.zeros(len(q));region[np.unique(broken)]=1.
        for _ in range(3):
            ring=np.zeros_like(region)
            np.maximum.at(ring,u,region[v])
            region=np.maximum(region,.58*ring)
        average=np.zeros_like(z)
        np.add.at(average,u,z[v])
        z+=.69*region[:,None]*(average/n-z)
        z=cage(z,edges,16.23)
    return z,len(broken),j
def run(sc,folder):
    from collections import Counter
    metal=shoot06.configure(sc)
    sc.frame_set(84)
    body=sc.objects[eva.BODY]
    keys=np.array([g.name.split(':')[-1]for g in body.vertex_groups])
    raw=np.load(HOME/'survey01/raw.npz')
    stats={}
    for s in SIDES:
        mask=raw['weights'][:,np.char.startswith(keys,s+'Hand')].sum(1)>.49
        tri=remap(np.flatnonzero(mask),raw['tri'],len(mask))
        bad=problems(raw['points'][mask]*1000,tri)
        if s==R:
            idx=np.flatnonzero(mask)
            print('STEP right',idx[bad],flush=True)
            z=(raw['points'][idx]-B[s+'Hand'])@glove[s]*[1,sign[s],1]*1000
            print('STEP sites',z[bad].round(2).tolist(),flush=True)
        stats[s]=dict(original=len(bad),labels=Counter(keys[raw['weights'][mask].argmax(1)][bad].ravel().tolist()))
    if 'raw'in sys.argv:return
    info=gloves(sc,fitting=True)
    tri=topology(body.data)
    skin=body.data.shape_keys.key_blocks
    delta={}
    for s,h in info.items():
        Q=glove[s]*[1.,sign[s],1.]
        idx=h['ids'];tr=remap(idx,tri,len(body.data.vertices))
        labels=keys[h['groups']]
        actual=lambda k:(eva.located(skin[k],body.matrix_world)[idx]-B[s+'Hand'])@Q*1000
        def position(k):
            d=np.empty(len(body.data.vertices)*3,'f')
            skin[k].data.foreach_get('co',d)
            T=np.array(body.matrix_world)
            return (d.reshape(-1,3)[idx]@T[:3,:3].T+T[:3,3]-B[s+'Hand'])@Q*1000
        xs=[position(0),*[position(s+str(i))for i in range(1,9)]]
        xs.append(xs[-1]+position(s+'Comfort')-xs[0])
        edges=np.unique(np.sort(np.vstack([tr[:,sel]for sel in [[0,1],[1,2],[0,2]]]),axis=1),axis=0)
        zs=[];stat=stats[s]['keys']=[]
        print('STEP original',s,stats[s],flush=True)
        for i,q in enumerate(xs):
            z,n,count=solve(q,tr,edges,labels,s)
            zs.append(z)
            norm=np.linalg.norm(z-q,axis=1)
            rec=dict(key=i,remaining=n,iterations=count,max_mm=norm.max(),edited=int((norm>.01).sum()),minimum=float(np.linalg.norm(z[:,:2]-pole,axis=1).min()))
            stat.append(rec)
            print('STEP outcome',s,i,n,count,round(norm.max(),2),rec['edited'],flush=True)
        delta[s]=np.asarray(zs)-xs
        mid=[]
        for i in range(9):
            for u in [.25,.5,.75]:
                bad=problems(zs[i]+u*(zs[i+1]-zs[i]),tr)
                if len(bad):mid.append([i,u,len(bad),Counter(labels[bad].ravel().tolist())])
        stats[s]['between']=mid
        print('VERIFIED between',s,[a[:3]for a in mid],flush=True)
    np.savez(folder/'shape.npz',**delta)
    dump(folder/'stats.json',stats)
if __name__=='__main__':run(lunar_stage.prepare(bpy.context.scene),start()[0])
