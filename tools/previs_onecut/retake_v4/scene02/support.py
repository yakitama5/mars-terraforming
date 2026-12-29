"""投擲の足の支持を、Bの足メッシュの変形後の最低点と接地制御時刻で検査する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contact import *
import numpy as np


def test():
    take=OUT/sys.argv[sys.argv.index('--')+1]
    a,s,b,w=list(grip.actors(sc))[1]
    prune(sc,{b})
    records=[]
    groups={g.index:g.name for g in b.vertex_groups}
    masks={}
    for side in 'LR':
        keep={i for i,name in groups.items() if name.startswith((side+'_Foot',side+'_Toe'))}
        assert keep,(side,list(groups.values()))
        masks[side]=np.flatnonzero([any(g.group in keep and g.weight>.15 for g in v.groups) for v in b.data.vertices])
    graph=bpy.context.evaluated_depsgraph_get()
    for tick in range(700*8,725*8+1):
        f=tick/8
        sc.frame_set(int(f),subframe=f%1.)
        xyz=absolute(b.evaluated_get(graph))
        row=dict(f=f)
        for side,idx in masks.items():
            foot=xyz[idx]
            leg=foot[np.argmin(foot[:,2])]
            row[side]=dict(low=leg.tolist(),gap_mm=1000*ground(leg),ankle=list(world(a,side+'_Foot')))
        records.append(row)
    save(take/'support.json',dict(controls=list(a['plant_contacts']),sole_vertices={k:len(m)for k,m in masks.items()},rows=records))

if __name__=='__main__':test()
