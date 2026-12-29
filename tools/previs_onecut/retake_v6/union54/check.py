"""実撮影を行わず、両章の原型・転写後の骨格・装着後の評価メッシュを照合。"""
from pathlib import Path
from types import SimpleNamespace
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'life31'),str(HERE.parent/'scene06')]
import deposit
deposit.choose(10)
import bpy,numpy as np,rig06,lunar_stage,eva,canvas,seam31
from surface06 import caked
from base06 import read,S,sha,dump,HOME
sc=lunar_stage.prepare(bpy.context.scene)
_,flag,_,_=rig06.bake(sc,read(deposit.ground.DIR/'geometry.json')['z'])
root=bpy.data.objects.new('Selenographic datum',None)
sc.collection.objects.link(root)
root.scale=(S,S,S)
for name in eva.CREW:sc.objects[name].parent=root
sc.view_layers[0].update()
body=sc.objects[eva.BODY]
caked(flag,True)
caked(body,False)
canvas.suit(body)
stage=SimpleNamespace(sc=sc,body=body,flag=flag,glass=sc.objects[eva.GLASS],shell=sc.objects[eva.SHELL])
chapter=sys.argv[sys.argv.index('--')+1]
if chapter=='scene07':
    for obj in [*root.children_recursive,body.data.shape_keys,flag.data.shape_keys]:
        ad=obj.animation_data
        if not ad or not ad.action:continue
        for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            pts=fc.keyframe_points
            data=np.empty((len(pts),2),'f')
            pts.foreach_get('co',data.ravel())
            data[:,0]-=360
            pts.foreach_set('co',data.ravel())
            fc.update()
        ad.action.update_tag()
    sc.frame_set(0)
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from union54 import union
from gasket45 import collar as reference
import pack
version=sha(HERE/'union.py')[:10]
folder=deposit.OUT.parent/'union54'/chapter/version
folder.mkdir(parents=True,exist_ok=True)
ref=body.copy()
ref.data=body.data.copy()
sc.collection.objects.link(ref)
old,_=reference.fit(ref)
old.name=old.data.name="Comparison"
# 保存済みカメラの行列とレンズを別のカメラに移し、装着中の書換えを検出。
from mathutils import Matrix
from transfer03 import array_hash
base=deposit.OUT.parent/chapter/'life31A/frames'
def protected():
    ledger=[]
    for path in sorted(base.glob('*.json')):
        d=read(path)
        view=d['camera'] if chapter=='scene06' else d['state']['view']['camera']
        cam=bpy.data.objects.new('Camera reference',bpy.data.cameras.new('Reference lens'))
        sc.collection.objects.link(cam)
        cam.matrix_world=Matrix(view['camera_world'])
        cam.data.lens=view['projection'][0][0]*cam.data.sensor_width/2
        ledger.append((d['frame'],cam))
    return ledger
cameras=protected()
def snapshot():
    result={}
    for t,cam in cameras:
        sc.frame_set(t)
        graph=bpy.context.evaluated_depsgraph_get()
        record=dict(camera=np.asarray(cam.matrix_world).tolist(),lens=cam.data.lens)
        for obj in (stage.shell,stage.glass,stage.flag):
            e=obj.evaluated_get(graph)
            record[obj.name]=array_hash(eva.located(e.data,e.matrix_world))
        result[str(t)]=record
    return result
before=snapshot()
pack.fit=union.fit
seam31.attach(stage,0 if chapter=='scene07' else 360,folder)
gear=stage.plss
assert snapshot()==before
dump(folder/'protected.json',dict(source=sha(HERE/'union.py'),same=before))
current=read(folder/'plss.json')['objects']
prior=read(deposit.OUT.parent/chapter/'life31A/plss.json')['objects']
assert all(current[k]==prior[k] for k in prior if k!=gear.name)
if chapter=="scene07":
    sys.path.insert(0,str(HERE.parents[1]/'retake_v4/scene07'))
    import animate07
    stage.arm=body.parent
    stage.head=sc.objects[eva.HEAD]
    route=animate07.Passage(read(HOME/'final01/handoff.json'))
    animate07.player(stage,route,folder)
def coords(o):
    e=o.evaluated_get(graph)
    return eva.located(e.data,e.matrix_world)/S

def tris(o):
    return [tuple(f.vertices) for f in o.data.polygons]

def distance(a,b):
    return float(np.linalg.norm(np.maximum(0,np.maximum(a.min(0)-b.max(0),b.min(0)-a.max(0)))))

def visibility(obj,area):
    x0,y0,w,h=area
    d=read(deposit.OUT.parent/chapter/f'life31A/frames/{t:04}.json')
    view=d['camera'] if chapter=='scene06' else d['state']['view']['camera']
    cam=np.array(view['camera_world'])
    fx=np.array(view['projection'])
    eye=Vector(cam[:3,3]/S)
    x,y=np.meshgrid(np.arange(w)+x0+.5,np.arange(h)+y0+.5)
    rays=(np.stack([(x/640-1)/fx[0,0],(1-y/360)/fx[1,1],-np.ones_like(x)],axis=-1)@cam[:3,:3].T).reshape(-1,3)
    tree=BVHTree.FromPolygons(coords(obj).tolist(),tris(obj))
    shade=0
    count={}
    for ray in rays:
        r=Vector(ray).normalized()
        hit,_,j,depth=tree.ray_cast(eye,r)
        point,_,_,limit=suit.ray_cast(eye,r)
        if hit is not None and (limit is None or depth<limit):
            key=str(obj.data.polygons[j].material_index)
            count[key]=count.get(key,0)+1
        elif point is not None and tree.ray_cast(point+sun*.00002,sun)[0] is not None:
            shade+=1
    return dict(area=area,slots=count,shade=shade)

faces=np.array(tris(gear))
shell_faces=tris(stage.shell)
glass_faces=tris(stage.glass)
body_faces=tris(body)
body_tri=np.array(body_faces)
sun=Vector(read(deposit.OUT.parent/'scene07/life31A/frames/0001.json')['state']['sun']['axis'])
with np.load(HOME/'sky720/body.npz') as source:
    hands=[source['Leftids'],source['Rightids']]
areas={212:(470,388,27,21),360:(469,461,27,24)} if chapter=='scene06' else {1:(466,462,27,24),40:(256,417,110,110),56:(103,443,130,124),64:(0,473,110,126)}
frames=range(116) if chapter=='scene07' else range(1,361)
rows=[]
for t in (areas if 'sample' in sys.argv else frames):
    sc.frame_set(t)
    graph=bpy.context.evaluated_depsgraph_get()
    a=coords(gear)
    p=coords(body)
    assert np.array_equal(p,coords(ref)) and np.array_equal(a[:6487],coords(old)[:6487])
    tree=BVHTree.FromPolygons(a.tolist(),faces.tolist())
    overlaps=[(i,j)for i,j in tree.overlap(tree)if i<j and not set(faces[i])&set(faces[j])]
    joint=sum(i<2736<=j for i,j in overlaps)
    pair=a[faces]
    n=np.cross(pair[:,1]-pair[:,0],pair[:,2]-pair[:,1])
    m=np.cross(pair[:,2]-pair[:,3],pair[:,0]-pair[:,3])
    folds=int(np.count_nonzero((n*m).sum(1)>=0))
    hits=sum(len(tree.overlap(BVHTree.FromPolygons(coords(o).tolist(),f)))
             for o,f in [(stage.shell,shell_faces),(stage.glass,glass_faces)])
    # 接続座付近の原型だけを抜き出す。
    foot=faces[2736:2736+16*40]
    b=a[foot.ravel()]
    use=((p>b.min(0)-.04)&(p<b.max(0)+.04)).all(1)
    near=body_tri[use[body_tri].any(1)]
    idx,local=np.unique(near.ravel(),return_inverse=True)
    seat=BVHTree.FromPolygons(a.tolist(),foot.tolist())
    touch=seat.overlap(BVHTree.FromPolygons(p[idx].tolist(),local.reshape(-1,3).tolist()))
    row=dict(t=t,shell_glass=hits,folds=folds,self=len(overlaps)-joint,joint=joint,
             seat=len(touch),hand=min(distance(a,p[h])for h in hands),flag=distance(a,coords(flag)))
    if t in areas:
        suit=BVHTree.FromPolygons(p.tolist(),body_faces)
        row.update(before=visibility(old,areas[t]),after=visibility(gear,areas[t]))
    rows.append(row)
    if t in areas or t%50==0:print(row,flush=True)
    assert not (hits or folds or row['self']) and row['hand']>0 and row['flag']>0 and touch and joint
if 'sample' not in sys.argv:
    dump(folder/'contacts.json',rows)
print('VERIFIED',chapter,len(rows),flush=True)
