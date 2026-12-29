"""実際の開口とニアクリップ、視野、紙と艇体基部。露光中心だけでなく1/8f単位で調べる。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame04 import *
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
def bounds(shot):
    sc=shot.sc
    shot.office.update()
    dg=shot.office.depsgraph
    obs={}
    trees={}
    for name in ('WS_Win_','WS_Bankers_Lamp','WS_Lamp_','WS_Desk_Top','WS_Blueprint_','WS_BackWall','WS_Wall','WS_Desk_Books'):
        for root in shot.study.room.children:
            if not root.name.startswith(name):continue
            for base in [root,*root.children_recursive]:
                if base.type!='MESH':continue
                obj=base.evaluated_get(dg)
                xyz=desk_check.coords(obj.data,obj.matrix_world).astype('d')
                pts=(xyz-np.array(LOCATION))@np.asarray(ROTATION.to_matrix())
                obs[base.name]=dict(root=root.name,low=pts.min(axis=0).tolist(),high=pts.max(axis=0).tolist())
                trees[base.name]=BVHTree.FromPolygons(xyz.tolist(),desk_check.faces(obj.data).tolist(),all_triangles=True)
    assert len(obs)>15
    rows=[]
    for f,r in shot.reference.items():
        if not 0<=f<=250:continue
        mat=np.array(r['camera_world'])
        near=r['clip_m'][0]
        x=near*18/r['lens_mm'];y=x*9/16
        probes=[[0,0,0],[0,0,-near],*[[x*i,y*j,-near]for i in (-1,1)for j in (-1,1)]]
        samples=np.array(probes)@mat[:3,:3].T+mat[:3,3]
        distances=[min((tree.find_nearest(tuple(p))[3],name)for name,tree in trees.items())for p in samples]
        d,name=min(distances)
        assert d>max(.008,2*math.hypot(x,y))
        rows.append(dict(frame=f,clearance_m=d,owner=name,near_radius_m=math.hypot(x,y),samples=samples.tolist()))
    return dict(bounds=obs,rows=rows,minimum=min(rows,key=lambda r:r['clearance_m']))
def record(shot,f):
    row=shot.put(f)
    layer=shot.office if shot.office.use else shot.dawn
    layer.update()
    dg=layer.depsgraph
    camera=shot.cam.evaluated_get(dg)
    def proj(v):
        p=world_to_camera_view(shot.sc,camera,v)
        return [1280*p.x,720*(1-p.y),p.z]
    if 510<f:
        cape=shot.cape
        pad=cape.root.evaluated_get(dg)
        hero=cape.hero.evaluated_get(dg)
        h=hero.matrix_world
        features={}
        for name,p,g in [('base',Vector((0,0,0)),pr.FOOT),('tip',Vector((0,0,pr.HEIGHT)),room.space(pr.TOP))]:
            a,b=proj(h@p),proj(g)
            features[name]=dict(on_hero=a,paper=b,delta=math.dist(a[:2],b[:2]))
        row['model']=dict(keypoints=features,scale=list(pad.scale),pad=[list(a)for a in pad.matrix_world],
            panels={o.name:list(o.evaluated_get(dg).location)for o in cape.panels},
            arms={o.name:list(o.evaluated_get(dg).matrix_basis.to_quaternion())for o in cape.coast.objects if o.name.startswith('Swing arm ')})
        if f==511:assert max(a['delta']for a in features.values())<1.,features
    if 40<=f<=438:
        arm=shot.sc.objects[RIG].evaluated_get(dg)
        row['joints']={s+'_'+k:proj(arm.matrix_world@arm.pose.bones[s+'_'+k].head)for s in 'LR' for k in ('Hand','Forearm','Mid1','Mid3','Index3','Thumb3','Pinky3')}
        row['point']=proj(shot.sc.objects['Pencil socket'].evaluated_get(dg).matrix_world.translation)
    return row
def run(sc,folder):test(Shot(sc,folder),folder)
def test(shot,folder):
    from guard04 import bay,launch_guard
    bay(shot,folder)
    data={}
    for f in [0,1,8,16,27,34,56,87,115,130,136,145,157,164,168,176,182,186,196,205,215,230,250,269,270,289,307,307.5,
             308,311,312.5,313,316,345,381,411,438,450,494,495,510,511,530,559,574,575,585,600,610,*range(620,649),652]:
        row=record(shot,f)
        if f==115:
            window=bounds(shot)
            dump(folder/'window.json',window)
            print('VERIFIED aperture',window['minimum']['clearance_m'],window['minimum']['frame'],flush=True)
        data[f]=row
        print('PROGRESS',f,row['mesh_error_mm'],row['framing'],flush=True)
    dump(folder/'stage.json',data)
    launch_guard(shot,folder)
    print('VERIFIED STAGE',len(data),flush=True)
if __name__=='__main__':run(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
