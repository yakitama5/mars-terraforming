"""保存済みの追加表を再度開き、全露光のID照合と剛体の分離下限を記録する。"""
from audit import *
import filter26,deluge

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify():
    a=clearance_bake.Supports()
    assert all((b[2,:2]==0).all() and b[2,2]>0 for _,_,b,_,_ in a.arms)
    bottom=min((v[:,2].min()+s.min())*b[2,2]+b[2,3] for v,_,b,_,s in a.arms)
    m=np.load(MODEL)
    outmost=np.fromfile(STEEL/'tree1.bin','f').reshape(-1,12)[:,:9].reshape(-1,3)
    radius=np.linalg.norm(outmost[:,:2].astype(float),axis=1).max()
    inner=min((t[:,:,:2]@(np.array([x,y])/np.sqrt(2))).min()
              for t,(x,y) in zip(np.split(m,4),[(1,1),(-1,1),(-1,-1),(1,-1)]))
    info=dict(geometry=digest(MODEL),mask=digest(OUT/'mask.npz'),faces=len(m),frames=[195,698],
              min_projection=float(inner),max_radius=float(radius),rocket_gap=float(inner-radius),
              arms_min_z=float(bottom),highest_z=float(m[:,:,2].max()),arm_gap=float(bottom-m[:,:,2].max()))
    assert info['arm_gap']>0 and info['rocket_gap']>0
    original=deluge.absorb
    filter26.install()
    wrapper=deluge.absorb
    filter26.install()
    assert wrapper is deluge.absorb
    table=np.memmap(STEEL/'exposures.bin',mode='r',dtype='f').reshape(-1,10)
    hit=np.load(OUT/'hits.npy')
    q=np.load(STEEL/'tracks.npy')
    expected=json.loads((OUT/'report.json').read_text())
    for k,name in enumerate(('primary','secondary','rebound')):
        active=(table[:,0]>=195)&(table[:,1]==k)
        f=table[active,0].astype(float)
        ids=table[active,2].astype(float)
        ix=np.flatnonzero(q[:,2]==k)
        keys=q[ix,0]*1024+q[ix,1]
        order=np.argsort(keys)
        j=ix[order[np.searchsorted(keys[order],ids*1024+f+.00001)-1]]
        age=(f-q[j,1])/30
        keep=filter26.keep(name,f,ids,age)
        assert not (keep&(hit[active]>0)).any()
        assert (~keep).sum()==expected[name]['masked']
        first=np.full(len(q),np.inf)
        np.minimum.at(first,j[~keep],f[~keep])
        assert np.all(f[keep]<first[j[keep]])
        frames=np.unique(f[~keep]).astype(int)
        info[name]=dict(count=len(f),masked=int((~keep).sum()),first=int(frames.min()),last=int(frames.max()),
                        reappearance=0,remaining=0,cycles=int(np.isfinite(first).sum()))
        for frame in (int(frames[-1]),195,345,195):
            win=f==frame
            idx=ids[win].astype(int)
            ages=np.zeros(int(q[ix,0].max())+1)
            ages[idx]=age[win]
            r=np.zeros_like(ages);r[idx]=1.
            assert np.array_equal(wrapper(name,frame,ages,r)[idx],keep[win].astype(float))
    print(info)
    (OUT/'verified.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':verify()
