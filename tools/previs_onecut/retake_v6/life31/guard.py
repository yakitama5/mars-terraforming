"""実撮影を行わず、両章の原型・転写後の骨格・装着後の評価メッシュを照合。"""
from pathlib import Path
from types import SimpleNamespace
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'scene06')]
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
folder=deposit.OUT.parent/'life31'/chapter/sha(HERE/'pack.py')[:10]
folder.mkdir(parents=True,exist_ok=True)
if 'measure' in sys.argv or 'motion' in sys.argv:
    original=body.copy()
    original.data=body.data.copy()
    sc.collection.objects.link(original)
seam31.attach(stage,0 if chapter=='scene07' else 360,folder)
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
if chapter=='scene07':
    sys.path.insert(0,str(HERE.parents[1]/'retake_v4/scene07'))
    import animate07
    stage.arm=body.parent
    stage.head=sc.objects[eva.HEAD]
    route=animate07.Passage(read(HOME/'final01/handoff.json'))
    animate07.player(stage,route,folder)
gear=stage.plss
if 'measure' in sys.argv:
    sys.path.insert(0,str(HERE))
    import measure
    measure.rays(sc,[original],folder,'before')
    measure.rays(sc,[body,gear],folder,'after')
faces=np.array([tuple(f.vertices)for f in gear.data.polygons])
motion='motion' in sys.argv
if motion:
    with np.load(HOME/'sky720/body.npz')as source:
        hands=np.r_[source['Leftids'],source['Rightids']]
        count=len(source['Leftids'])
        tri=source['tri']
        touch=tri[np.isin(tri,hands).any(1)]
        glove_ids,index=np.unique(touch.ravel(),return_inverse=True)
        glove_triangles=index.reshape(-1,3).tolist()
    stationary=np.ones(len(body.data.vertices),bool)
    xyz=eva.raw(original.data)
    stationary[np.any(xyz!=eva.raw(body.data),axis=1)]=False
    # 補間の端に変位が丸められる 1 頂点も、重みが変わったものとして除く。
    for i in np.flatnonzero((xyz[:,2]>.69)&(xyz[:,2]<.82)&(xyz[:,1]<-.12)):
        a=[(g.group,g.weight)for g in original.data.vertices[int(i)].groups]
        b=[(g.group,g.weight)for g in body.data.vertices[int(i)].groups]
        if a!=b:stationary[i]=False
    assert stationary[hands].all() and stationary.sum()>=39377
    def distance(a,b):
        return float(np.linalg.norm(np.maximum(0,np.maximum(a.min(0)-b.max(0),b.min(0)-a.max(0)))))
rows=[]
frames=range(116) if chapter=='scene07' else range(1,361)
if 'measure' in sys.argv:frames=[56]
for t in frames:
    sc.frame_set(t)
    graph=bpy.context.evaluated_depsgraph_get()
    e=gear.evaluated_get(graph)
    a=eva.located(e.data,e.matrix_world)/S
    if motion:
        ref=original.evaluated_get(graph)
        actual=body.evaluated_get(graph)
        same=np.array_equal(eva.raw(ref.data)[stationary],eva.raw(actual.data)[stationary])
        fl=flag.evaluated_get(graph)
        p=eva.located(actual.data,actual.matrix_world)/S
        glove=p[hands]
        clearance=min(distance(a,glove[:count]),distance(a,glove[count:]))
        gauntlet=BVHTree.FromPolygons(p[glove_ids].tolist(),glove_triangles,all_triangles=True)
        hits=gauntlet.overlap(BVHTree.FromPolygons(a.tolist(),faces.tolist()))
        cloth=eva.located(fl.data,fl.matrix_world)/S
        rows.append(dict(t=t,same=same,hand=clearance,glove_intersections=len(hits),flag=distance(a,cloth)))
        continue
    tree=BVHTree.FromPolygons(a.tolist(),faces.tolist())
    shell=stage.shell.evaluated_get(graph)
    m=Matrix.Scale(1./S,4)@shell.matrix_world
    b=eva.located(shell.data,m)
    hits=tree.overlap(BVHTree.FromPolygons(b.tolist(),[tuple(f.vertices)for f in shell.data.polygons]))
    # 隣接面を除き、口金や曲がりの内側の自己交差を調べる。
    overlaps=[(i,j)for i,j in tree.overlap(tree)if i<j and not set(faces[i])&set(faces[j])]
    pair=a[faces]
    n=np.cross(pair[:,1]-pair[:,0],pair[:,2]-pair[:,1])
    m=np.cross(pair[:,2]-pair[:,3],pair[:,0]-pair[:,3])
    folds=int(np.count_nonzero((n*m).sum(1)>=0))
    joint=[(i,j)for i,j in overlaps if i<2736<=j] # 口金を前当てに差し込む。
    rows.append(dict(t=t,hits=len(hits),folds=folds,self=len(overlaps)-len(joint),
                     joint=len(joint),earliest=min((j for i,j in joint),default=-1)))
    if t%25==0:print('STEP',rows[-1],flush=True)
if motion:
    dump(folder/'motion.json',rows)
    assert all(r['same'] and not r['glove_intersections'] and r['flag']>0 for r in rows)
    print('VERIFIED motion',len(rows),stationary.sum(),[min(r[k]for r in rows)for k in ('hand','flag')])
else:
    if 'measure' not in sys.argv:dump(folder/'contacts.json',rows)
    print('VERIFIED samples',len(rows),'hits,folds,self',[max(r[k]for r in rows)for k in ('hits','folds','self')])
