"""接触表で形状が変化した露光を再検査。未変更部分は surfaces.py の判定と照合。"""
from surfaces import *
import filter26
def run():
    fan=torrent(facet.make_fan())
    lib,t=compile_lib()
    old=np.array(json.loads((OUT/'torrent.json').read_text()))
    tips=filter26.tips()
    checks=0
    for f,cuts in tips.items():
        n=f+97
        raw=fan.mesh(n)
        vel=30.*(fan.mesh(n+.5)-fan.mesh(n-.5))
        p,v=filter26.trim(f,raw,vel)
        start=p.astype('f').astype('d')
        delta=(p+v/30.).astype('f').astype('d')-start
        rows=old[(old[:,0]==f)&(old[:,5]==0),2].astype(int)//28
        bounds={j:k for j,k,x in cuts}
        assert all(i%52>=bounds[i//52] for i in rows)
        for j,k,x in cuts:
            for arr in (start,delta):
                a=arr.reshape(320,53,7,3)[j,k+1:]
                assert np.all(a==a[0])
        qs=fan.quads.reshape(320,52,7,4)
        changed=np.vstack([qs[j,k] for j,k,x in cuts if x>0]) if any(x>0 for j,k,x in cuts) else None
        if changed is None:continue
        ids=np.ascontiguousarray(changed[:,[[0,1,2],[0,2,3],[0,1,3],[1,2,3]]].reshape(-1,3),dtype='i')
        out=facet.check(lib,f,ids,start,delta,np.ones(len(start)))
        assert not np.any(out[:,:,0]),f
        checks+=len(ids)
    assert set(old[old[:,5]==0,0])==set(tips)
    summary=dict(frames=len(tips),cut_strands=sum(map(len,tips.values())),changed_triangles=checks,
                 remaining=0,tips=hashlib.sha256((OUT/'tips.npy').read_bytes()).hexdigest())
    print(summary)
    (OUT/'clips.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':run()
