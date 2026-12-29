"""撮影時と同じ乱数、放出時刻、解析速度で全露光の粒を取得する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import deluge_bake as sim
import deluge,steel_mask
import numpy as np,json
OUT=sim.ROOT/'steel01'
def verify():
    w,b=sim.rig()
    proof=dict(contacts=sim.sha(deluge.TABLE),frames={},totals={})
    old=np.load(sim.ROOT.parent/'reviews/I08l/tower.npz')['crossings']
    old_ids=np.unique(old[:,0].astype(int))
    assert len(old_ids)==48
    with (OUT/'exposures.bin').open('wb') as dst:
        for kind,name in enumerate(sim.NAMES[:3]):
            rows={}
            for f in (range(65,528) if kind<2 else range(254,479)):
                p,v,r,t,*_=sim.raw(w,b,name,f)
                start=steel_mask.gate(name,f,t,r)
                used=deluge.absorb(name,f,t,r)
                lives=np.flatnonzero(used>0)
                if name=='primary' and f==405:
                    assert not used[old_ids].any()
                    assert np.max(abs(p[old[:,0].astype(int)]-old[:,1:4]))<1.e-6
                    proof['tower_old']=old_ids.tolist()
                if name=='primary' and f==111:assert used[4741]==0.
                rows[f]=[int(np.sum(r>0)),int(np.sum(start>0)),len(lives)]
                radii=np.broadcast_to(sim.radius(name,t),t.shape)*used
                arr=np.column_stack([np.full(len(lives),f),np.full(len(lives),kind),lives,p[lives],v[lives],radii[lives]])
                arr.astype('f').tofile(dst)
            proof['frames'][name]=rows
            proof['totals'][name]=np.array(list(rows.values())).sum(0).tolist()
            print(name,proof['totals'][name],flush=True)
    proof['columns']=['raw','after_emission_gate','after_absorption']
    (OUT/'exposures.json').write_text(json.dumps(proof))
if __name__=='__main__':verify()
