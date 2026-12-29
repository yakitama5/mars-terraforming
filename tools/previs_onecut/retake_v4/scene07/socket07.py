from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

from contact07 import *
from clothcheck06 import segment
def inspect(shot):
    ship=shot.ship;stage=shot.stage
    rows=[]
    for f in [121,69,98,121,145,185,201,280,301,560]:
        shot.settle(f,True)
        dg=bpy.context.evaluated_depsgraph_get()
        fixed=oc.fixed(shot,dg)[0]
        actor=ship.cabin[0]
        inv=oc.metric(ship.root)
        p,faces=oc.geometry([actor],dg,inv)
        g=labels(actor)
        report=dict(f=f,fixed=fixed)
        for j,k in enumerate(['Left','Right']):
            ids=np.array([v.index for v in actor.data.vertices if any(k+'Hand'in actor.vertex_groups[z.group].name and z.weight>.15 for z in v.groups)],int)
            xyz,tri0=oc.geometry(oc.mesh(ship.items,'Arm support '+str(j)),dg,inv)
            active=tree(xyz,tri0)
            if not j and f==121 and not rows:ref=xyz.copy();refp=p[ids].copy()
            dist=np.array([active.find_nearest(v)[3]for v in p[ids]])*1000
            idp=ids[np.argmin(dist)]
            report[k]={'count':len(ids),'nearest':idp,'coordinate':p[idp].tolist(),'dist':min(dist),'extent':box0(xyz),'drift':[float(np.abs(xyz-ref).max()),float(np.abs(p[ids]-refp).max())]if not j else None}
        for ob in [stage.shell,stage.glass]:
            coords,topo=oc.geometry([ob],dg,inv)
            pairs=tree(coords,topo).overlap(tree(p,faces))
            x,y=np.array(pairs).T if pairs else ([],[])
            first=coords[topo[x]].astype(float);other=p[faces[y]].astype(float)
            a,pt,u=segment(first,other);b,ps,v=segment(other,first)
            n=np.concatenate([pt[u],ps[v]])
            transform=inv@stage.head.evaluated_get(dg).matrix_world
            q=(n-np.array(transform.translation))@np.array(transform)[:3,:3]
            report[ob.name]=dict(count=len(n),bounds=box0(q)if len(n)else [],groups=np.unique(g[faces[y]]).tolist())
        print('STEP sockets',f,report['Left'],report[stage.glass.name],flush=True)
        rows.append(report)
    seal(shot.folder/'socket.json',rows)
def box0(x):return [x.min(0).tolist(),x.max(0).tolist()]
if __name__=='__main__':
    folder,args=start();inspect(Stage(folder))

