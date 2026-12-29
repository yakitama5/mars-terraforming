"""室内座標mmの評価三角形で収納と作業台の干渉を総当たり。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import assemblycheck as check
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from itertools import combinations
from desk_check import faces,coords
from frame04 import LOCATION,ROTATION
from basis04 import dump
import numpy as np
folder=check.OUT/'scene04'/sys.argv[-1]
folder.mkdir(exist_ok=True)
def test(shot):
    items={}
    detail={}
    saved={}
    dg=shot.office.depsgraph
    for obj in shot.study.room.children_recursive:
        if obj.type not in ('MESH','FONT') or obj.hide_render:continue
        if any(s in obj.name for s in ['VonBraun','Engineer','hair','Hand','Pencil','_Ruler']):continue
        ev=obj.evaluated_get(dg)
        me=ev.to_mesh()
        p=((coords(me,ev.matrix_world)-np.array(LOCATION))@np.array(ROTATION.to_matrix()))*1000
        tri=faces(me)
        ev.to_mesh_clear()
        if not len(tri) or p[:,2].max()<0:continue
        lo=p.min(0); hi=p.max(0)
        name=obj.name
        items[name]=[lo,hi,p,tri,None]
        detail[name]=[lo.tolist(),hi.tolist(),len(tri)]
        if name.startswith(('WS_LeftBooks','WS_RightBooks','WS_Shelf','WS_RightShelf')):
            saved[name]=p.astype('f')
            saved[name+'_t']=tri
        if name=='WS_LeftBooks_Lo_A_M0':
            mat=obj.active_material
            for n in mat.node_tree.nodes:
                print(n.name,[(s.name,s.links[0].from_node.name if s.is_linked else s.default_value)for s in n.inputs if s.type in ('VALUE','RGBA','VECTOR')][:16])
            print('DATA',obj.data.users,obj.data.has_custom_normals,tuple(obj.parent.location))
        if obj.parent.name=='WS_Bankers_Lamp':
            tree=BVHTree.FromPolygons(p.tolist(),tri.tolist(),all_triangles=True)
            pos=Vector((-381,151,869)); q=(Vector((-690,601,1057))-pos).to_track_quat('-Z','Y')
            for x,y in ((395,160),(398,160),(1100,267),(1132,279),(1098,243),(750,235)):
                ray=q@Vector((x-640,360-y,-1280*59/36)).normalized()
                pt,n,k,d=tree.ray_cast(pos,ray)
                if pt is None:continue
                v=ray.reflect(n)
                print('RAY',x,y,k,pt,n,v,[(s,round(np.degrees(v.angle(1000*o.location-pt)),1))for s,(o,w) in shot.study.lamps.items()if v.angle(1000*o.location-pt)<.72])
    def get(r):
        if r[-1] is None:r[-1]=BVHTree.FromPolygons(r[2].tolist(),r[3].tolist(),all_triangles=True)
        return r[-1]
    hits={}
    books={}
    for a,b in combinations(items,2):
        r,s=items[a],items[b]
        gaps=np.maximum(r[0]-s[1],s[0]-r[1])
        if 'Books' in a+b and gaps.max()<50:books[a+'/'+b]=gaps.tolist()
        if gaps.max()>0:continue
        count=len(get(r).overlap(get(s)))
        if count:hits[a+'/'+b]=count
    dump(folder/'room.json',dict(bounds=detail,cross=hits,book_gaps=books))
    np.savez_compressed(folder/'room.npz',**saved)
    print('CROSS',hits,flush=True)
    raise SystemExit(0)
check.relight=test
if folder.name!='fit47':
    from bindings04 import bind
    base=check.dress
    def prepare(shot):
        base(shot)
        bind(shot)
    check.dress=prepare
check.inspect(folder)
