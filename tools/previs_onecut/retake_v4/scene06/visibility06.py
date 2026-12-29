"""投影された地球上の各視線の最初の遮蔽を調べ、地球の出入りを定量化。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from movement06 import *
def analyze(sc,folder,args):
    hand,subs,flag,postBVH,fp,ftri=setup(sc,folder,False)
    earth=sc.objects['Distant Earth']
    earth.location=(24.,300.,48.5)
    sc.view_layers[0].update()
    radius=earth.dimensions.x/2
    print('VERIFIED earth radius',radius,list(earth.dimensions),flush=True)
    n=13
    y,x=np.meshgrid(*[np.linspace(-1,1,2*n+1)]*2)
    ring=x*x+y*y<.998
    x=x[ring];y=y[ring]
    lead=np.array(earth.location)
    results=[]
    for t in np.arange(103,128 if args==["early"]else 242,1. if not args else .5):
        cam=camera_trace.sample(sc,float(t),N,G0)
        origin=np.array(cam['position_m'])/S
        graph=bpy.context.evaluated_depsgraph_get()
        axis=unit(lead-origin)
        u=unit(np.cross(axis,Z));v=np.cross(u,axis)
        dst=lead+radius*(x[:,None]*u+y[:,None]*v)
        projection=project(dst,cam)
        rays=(dst-origin)
        rays/=norm(rays)[:,None]
        live=np.logical_and((projection>=0).all(1),(projection<[1280,720]).all(1))
        off=int((~live).sum())
        visible={}
        outlines={}
        for label,obj in [('visor',sc.objects[eva.GLASS]),('helmet',sc.objects[eva.SHELL]),('suit',sc.objects[eva.BODY]),('flag',flag)]:
            o=obj.evaluated_get(graph)
            p=eva.located(o.data,o.matrix_world)/S
            ids=topology(o.data)
            local=p-origin
            screen=project(p,cam)
            if label=='flag':screen=screen[(p[:,2]>1.23)&(np.hypot(*p[:,:2].T)<.034)]
            outlines[label]=box(screen).tolist()
            bvh=exact_bvh(local,ids)
            idx=np.flatnonzero(live)
            hit=[bvh.ray_cast((0.,0.,0.),d)[0]is not None for d in rays[idx].tolist()]
            live[idx]=~np.asarray(hit,dtype=bool)
            visible[label]=sum(hit)
        edge=min(outlines['flag'][0][0]-outlines[k][1][0]for k in ['helmet','visor'])
        results.append(dict(t=t,center=project(lead,cam).tolist(),blocked=visible,edge_px=edge,boxes=outlines,rays=len(x),visible=int(live.sum()),outside=off))
        if t%10==0:print('STEP sky',t,int(live.sum()),visible,round(edge,1),flush=True)
    dump(folder/'visibility.json',results)
    print('VERIFIED sky',len(results),flush=True)
def norm(a):return np.linalg.norm(a,axis=-1)
if __name__=='__main__':
    folder,args=start()
    analyze(lunar_stage.prepare(bpy.context.scene),folder,args)
