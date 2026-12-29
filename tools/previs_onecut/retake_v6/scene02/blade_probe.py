"""草の実配置から前面の三角形と幅を測る。レンダーは行わない。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from blade_scan import *
from grip import faces
from mathutils.bvhtree import BVHTree
from collections import Counter
from plate import crosswind
import tremor,lens,afterstep,bow_rig

def stage():
    tremor.calibrate(c.read(BASE/'oat05/rail.json')['chosen'])
    afterstep.prepare(c)
    if '--crosswind' in sys.argv:
        c.shot_path.PathCurve=tremor.Tripod
        c.shot_path.make(sc)
        c.shot_path.rims(sc)
        c.relight.configure(sc,'chosen')
        c.camera_c1.restore(sc.camera,c.read(c.V4/'handoff.json')['handles'],756)
        tremor.bake(sc.camera)
    field=c.fields.Fields(sc)
    seed=lens.seed(sc)
    tremor.oats(sc,seed)
    afterstep.install(sc,seed,c,out,"panicle")
    bow_rig.apply(sc,seed,c,out)
    if '--new' in sys.argv:
        import blade
        c.write(out/'change.json',blade.apply(sc))
    if '--crosswind' in sys.argv:
        # 検査に不要な形状を隠し、元のカメラ、横風と穂だけを評価する。
        prior=[(o,o.hide_viewport)for o in sc.objects if o.type in ('MESH','VOLUME','CURVE') and o.name!=crosswind.NAME]
        for ob,_ in prior:ob.hide_viewport=True
        crosswind.plant(sc,out,c)
        for ob,h in prior:ob.hide_viewport=h
    qa,_=c.footing.prepare(sc,field)
    c.write(out/('foot-new.json'if '--new'in sys.argv else 'foot.json'),qa)
    sc.frame_set(536)
    # 測定用に前景窓に届く6mまでの株に限定。元の入力は保持。
    for ob,mesh,pts,attrs in field.layers:
        v=world(pts,ob)
        chosen=(np.linalg.norm(v[:,:2],axis=1)<6)
        active=bpy.data.meshes.new('Window')
        active.vertices.add(int(chosen.sum()))
        active.vertices.foreach_set('co',pts[chosen].ravel())
        for name,(key,typ,values) in attrs.items():
            target=active.attributes.new(name,typ,'POINT')
            target.data.foreach_set(key,values[chosen].ravel())
        active.update()
        ob.data=active
    for o in sc.objects:
        if o.type!='MESH' or not any(k in o.name for k in ['Steppe ','field layer','template L','Tall oat','Crushed grass','Serengeti basin','Blade ','Wind oat']):o.hide_viewport=True

def batches(graph):
    for o in sc.objects:
        if o.type=='MESH' and not o.hide_viewport and not o.hide_render and 'template L' not in o.name:
            obj=o.evaluated_get(graph)
            if len(obj.data.polygons):
                yield o.name,world(get_xyz(obj.data.vertices),obj),faces(obj)
    tally=Counter()
    templates={}
    for ref in graph.object_instances:
        if not ref.is_instance:continue
        obj=ref.object
        if 'template L' not in obj.name:continue
        key=obj.name
        tally[key]+=1
        if key not in templates:templates[key]=(get_xyz(obj.data.vertices),faces(obj))
        v,f=templates[key]
        mat=np.array(ref.matrix_world)
        yield key,v@mat[:3,:3].T+mat[:3,3],f
    print('instances',tally,flush=True)

def rays(t,side=False):
    sc.frame_set(t)
    graph=bpy.context.evaluated_depsgraph_get()
    folder=BASE/'oat14'/('side' if side else 'frames')
    record=c.read(folder/f'{t:04}.json')
    mat=np.array(record['camera']if side else record['camera']['camera_world'])
    region=(0,0,162,430) if side else (540,90,735,150)if t==536 else (714,249,850,462)
    x,y,end,bottom=region
    focal=854/record['width']if side else 854*record['camera']['lens_mm']/36
    vertices=[]
    polygons=[]
    labels=[]
    offset=0
    for name,v,f in batches(graph):
        q=(v-mat[:3,3])@mat[:3,:3]
        uv=[427,240]+q[:,:2]*focal*(1 if side else 1/np.maximum(-q[:,2:],.0001))*[1,-1]
        sel=((uv[:,0]>x-42)&(uv[:,0]<end+42)&(uv[:,1]>y-42)&(uv[:,1]<bottom+42)&(q[:,2]<0))
        if not sel.any():continue
        ids=np.where(sel[f].any(1))[0]
        keep,tri=np.unique(f[ids],return_inverse=True)
        vertices.extend(q[keep].tolist())
        polygons.extend((tri.reshape(-1,3)+offset).tolist())
        labels.extend((name,int(i))for i in ids)
        offset+=len(keep)
    tree=BVHTree.FromPolygons(vertices,polygons,all_triangles=True)
    tally=Counter()
    hits=[]
    for j in range(y,bottom+1):
        for i in range(x,end+1):
            a,b=(i+.5-427)/focal,(240-j-.5)/focal
            origin,direction=((a,b,0),(0,0,-1))if side else ((0,0,0),(a,b,-1))
            pt,n,k,d=tree.ray_cast(origin,direction)
            if k is None:continue
            name,fid=labels[k]
            tally[name]+=1
            hits.append([i,j,name,fid,d])
    print(t,side,len(vertices),tally.most_common(10),flush=True)
    stem=('side'if side else'view')+str(t)+('-new'if '--new' in sys.argv else '')
    c.write(out/(stem+'.json'),hits)

if __name__=='__main__':
    stage()
    for t in (451,536,541,544):rays(t)
    rays(541,True)
