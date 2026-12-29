"""新しい草の材質について目視に先立つ形状、植生、視線測定。"""
import sys,pathlib,hashlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from meadow_probe import *
import meadow,blade,blade_probe
from blade_audit import signature
from mathutils.bvhtree import BVHTree
from grip import faces
from plate import crosswind
import afterstep,bow_rig

def build():
    tremor.calibrate(c.read(BASE/'oat05/rail.json')['chosen'])
    afterstep.prepare(c)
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
    def state():
        h=hashlib.sha256()
        h.update(signature().encode())
        for o in (seed,sc.objects[bow_rig.LINK]):
            for key in o.data.shape_keys.key_blocks:h.update(get_xyz(key.data).tobytes())
        return h.hexdigest()
    start=state()
    record=meadow.apply(sc)
    assert state()==start
    record['steppe_motion_and_hero_sha']=start
    c.write(out/'materials.json',record)
    print('materials',record['Steppe 0'],record['Steppe 1'],flush=True)
    prior=[(o,o.hide_viewport)for o in sc.objects if o.type in ('MESH','VOLUME','CURVE') and o.name!=crosswind.NAME]
    for ob,_ in prior:ob.hide_viewport=True
    crosswind.plant(sc,out,c)
    for ob,h in prior:ob.hide_viewport=h
    qa,_=c.footing.prepare(sc,field)
    c.write(out/'foot.json',qa)
    assert c.read(out/'foot.json')==c.read(BASE/'oat15/foot.json')
    # 遠方の配置ノードは寸法と密度を保ち、検査する視線が届く6m内だけを評価する。
    sc.frame_set(536)
    for ob,mesh,pts,attrs in field.layers:
        chosen=np.linalg.norm(world(pts,ob)[:,:2],axis=1)<6
        active=bpy.data.meshes.new('Nearby')
        active.vertices.add(int(chosen.sum()))
        active.vertices.foreach_set('co',pts[chosen].ravel())
        for name,(key,typ,values) in attrs.items():
            target=active.attributes.new(name,typ,'POINT')
            target.data.foreach_set(key,values[chosen].ravel())
        active.update()
        ob.data=active
    for o in sc.objects:
        if o.type!='MESH' or not any(k in o.name for k in ['Steppe ','field layer','template L','Tall oat','Crushed grass','Serengeti basin','Blade ','Wind oat','Wild oat']):o.hide_viewport=True

def arrays(ob):
    m=ob.data
    data=[]
    for label in [*blade.SLOTS,meadow.ATTRIBUTE]:
        arr=np.empty((len(m.vertices),3),'f')
        m.attributes[label].data.foreach_get('vector',arr.ravel())
        data.append(arr)
    return np.concatenate(data,axis=1)

def visible(t):
    sc.frame_set(t)
    graph=bpy.context.evaluated_depsgraph_get()
    camera=c.read(BASE/f'oat15/frames/{t:04}.json')['camera']
    m=np.array(camera['camera_world'])
    focal=854*camera['lens_mm']/36.
    pieces=[]
    index=[]
    layers=[]
    legend=[]
    count=0
    # 対象は前景の左右全幅。地面、周囲の葉、主穂も遮蔽物に含める。
    for name,v,tri in blade_probe.batches(graph):
        q=(v-m[:3,3])@m[:3,:3]
        front=-q[:,2]
        valid=(front>.035)&(front<6.0)
        if not valid.any():continue
        keep=np.flatnonzero(valid[tri].any(1))
        ids,remap=np.unique(tri[keep],return_inverse=True)
        index.append(remap.reshape(-1,3)+count)
        count+=len(ids)
        pieces.append(q[ids])
        if name not in legend:legend.append(name)
        layers.append(np.column_stack([np.full(len(keep),legend.index(name),int),keep]))
    points=np.concatenate(pieces)
    cells=np.concatenate(index)
    loc=np.concatenate(layers)
    tree=BVHTree.FromPolygons(points.tolist(),cells.tolist(),all_triangles=True)
    del pieces,index,layers
    rays=[]
    for y in range(240,480):
        for x in range(854):
            p,_,k,d=tree.ray_cast((0,0,0),((x+.5-427)/focal,(240-y-.5)/focal,-1))
            if k is not None:rays.append([x,y,k,*p])
    del tree
    hits=np.array(rays)
    which=hits[:,2].astype(int)
    res=[]
    for i,steps,group in [(0,6,12),(1,5,10)]:
        name='Steppe '+str(i)
        ids=loc[which,0]==legend.index(name)
        keys=which[ids]
        face_id=loc[keys,1]
        ob=sc.objects[name].evaluated_get(graph)
        tri=faces(ob)[face_id]
        x,y=hits[ids,:2].T
        a,b,d=points[cells[keys]].transpose(1,0,2)
        s=hits[ids,3:]-a
        u,v=b-a,d-a
        n=np.cross(u,v)
        dot=lambda x,y:(x*y).sum(1)
        inv=1./np.maximum(dot(n,n),1.e-25)
        h=dot(np.cross(s,v),n)*inv
        k=dot(np.cross(u,s),n)*inv
        coeff=np.stack((1-h-k,h,k),axis=1)
        attr=(arrays(ob)[tri]*coeff[:,:,None]).sum(1)
        blade_id=face_id//(2*steps)
        clumps=blade_id//group
        old=np.isin(clumps,c.read(BASE/'blade01/clumps.json')[name])
        n/=np.maximum(1.e-10,np.linalg.norm(n,axis=1,keepdims=True))
        back=(n*hits[ids,3:]).sum(1)>0
        res.append(np.column_stack((x,y,blade_id,np.full(len(x),i),clumps,old,back,-hits[ids,5],attr)))
    data=np.concatenate(res)
    print('foreground',t,len(rays),len(data),flush=True)
    np.savez_compressed(out/f'front{t}',data=data,focus=camera['focus_m'])

if __name__=='__main__':
    build()
    for f in [451,498,421,522]:visible(f)
