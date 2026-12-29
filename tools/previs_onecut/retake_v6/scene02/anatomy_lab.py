"""I02d 衣装と腕、被毛と地肌の見えている部分を、原板の画素から逆投影する。"""
import sys,pathlib
sys.dont_write_bytecode=True
here=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from plate import c
from settle import BASE
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from footing import world,get_xyz,FUR
import grip,daylight,pelage

def shoot(new=False):
    out=BASE/('anatomy09' if new else 'anatomy01')
    out.mkdir(exist_ok=True)
    sc=c.bpy.context.scene
    a,s,body,w=list(grip.actors(sc))[1]
    guard=sc.objects[FUR]
    wool=[guard,sc.objects['Wool undercoat'],sc.objects['Ankle wool'],guard.parent]
    hunter=[body,sc.objects['Hunter B • loose hairs and fur']]
    for o in sc.objects:
        if o.type in ('MESH','VOLUME','CURVE') and o not in hunter+wool:o.hide_viewport=True
    if new:
        import underfur
        original=underfur.prepare(sc)
    daylight.install(sc)
    pelage.install(sc)
    if new:c.write(out/'model.json',underfur.install(sc,original))
    if new:wool.append(sc.objects[underfur.COVER])
    graph=c.bpy.context.evaluated_depsgraph_get()
    for o in hunter+wool:
        print(o.name,[k.name for k in o.data.attributes],len(o.data.vertices),[k.name for k in o.modifiers],flush=True)
    for n,x0,y0,width,height,models in ((639,85,125,205,207,hunter),(685,90,160,282,228,hunter),(541,315,50,403,293,wool),(612,529,88,259,244,wool),(649,537,85,262,230,wool)):
        m=c.read(BASE/f'sun04/frames/{n:04}.json')['camera']
        mat=np.array(m['camera_world'])
        eye=Vector(mat[:3,3])
        focal=854*m['lens_mm']/36
        t=c.source(n)
        sc.frame_set(int(t),subframe=t%1)
        mapping=[]
        for i,o in enumerate(models):
            ev=o.evaluated_get(graph)
            pts=world(get_xyz(ev.data.vertices),ev)
            p=(pts-mat[:3,3])@mat[:3,:3]
            xy=np.array([427.,240.])+p[:,:2]/(-p[:,2:])*focal*np.array([1,-1])
            near=(abs(xy[:,0]-x0-width/2)<width/2+12)&(abs(xy[:,1]-y0-height/2)<height/2+12)
            faces=grip.faces(ev)
            f=faces[near[faces].any(1)]
            if not len(f):continue
            ids,idx=np.unique(f,return_inverse=True)
            tree=BVHTree.FromPolygons(pts[ids].tolist(),idx.reshape(-1,3).tolist(),all_triangles=True)
            attr=[]
            for k in ('Forearm exposure','rust_mantle_pursuit','russet_mantle','Arm only','Pelt only'):
                v=np.zeros(len(pts),'f')
                if k in ev.data.attributes:ev.data.attributes[k].data.foreach_get('value',v)
                attr.append(v)
            mapping.append((i,tree,f,np.array(attr).T,get_xyz(o.data.vertices)))
        data=np.full((height,width,10),-1.,'f')
        for j,y in enumerate(range(y0,y0+height)):
            for k,x in enumerate(range(x0,x0+width)):
                ray=Vector(mat[:3,:3]@np.array([(x+.5-427)/focal,(240-y-.5)/focal,-1]))
                near=1000.
                for i,tree,faces,attr,local in mapping:
                    hit,normal,idx,d=tree.ray_cast(eye,ray)
                    if idx is not None and d<near:
                        near=d
                        v=faces[idx][0]
                        data[j,k]=[i,v,*attr[v],*local[v]]
        np.savez(out/f'{n}.npz',pixels=data,origin=(x0,y0))
        print(n,np.unique(data[:,:,0],return_counts=True),flush=True)
if __name__=='__main__':shoot('--new'in sys.argv)
