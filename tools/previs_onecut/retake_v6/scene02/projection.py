"""評価済みの髪と右掌の投影および指の対向を本番カメラで調べる。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from settle import BASE
import grip,opposition,casting,numpy as np
from footing import world,get_xyz
from timing import source
from throw import world as joint
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sc=c.bpy.context.scene
a,s,b,w=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (b,w):o.hide_viewport=True
whip='--whip' in sys.argv
if whip:casting.camera(c.lens,c.shot_path,True)
c.shot_path.PathCurve=c.lens.Lens
c.shot_path.make(sc)
opposition.resculpt(sc)
casting.solve(sc,True,whip,True)
graph=c.bpy.context.evaluated_depsgraph_get()
faces=grip.faces(b)
entries=[]
print('HEAD',[(v.name,v.index)for v in b.vertex_groups if 'Head' in v.name or 'Neck' in v.name])
def group(name):
    idx=b.vertex_groups[name].index
    return np.array([any(g.group==idx and g.weight>.5 for g in v.groups)for v in b.data.vertices])
head=group('Head')
hand=group('R_Hand')
for n in [600,612,624,639,*range(644,666),670,676,680,683,685,686,687,688,689,690,691,692,693]:
    t=source(n)
    sc.frame_set(int(t),subframe=t%1)
    obj=b.evaluated_get(graph)
    v=world(get_xyz(obj.data.vertices),obj)
    m=np.array(sc.camera.matrix_world.inverted())
    def project(vertices):
        p=vertices@m[:3,:3].T+m[:3,3]
        return np.array([427,240])+p[:,:2]/(-p[:,2:])*854*sc.camera.data.lens/36*np.array([1,-1])
    h,g=[project(v[mask])for mask in (head,hand)]
    def mesh(mask):
        idx,base=np.unique(faces[mask[faces].all(axis=1)],return_inverse=True)
        return BVHTree.FromPolygons(v[idx].tolist(),base.reshape(-1,3).tolist(),all_triangles=True)
    hits=len(mesh(head).overlap(mesh(hand)))
    elbow,wrist,center=project(np.array([joint(a,'R_Forearm'),joint(a,'R_Hand'),s.matrix_world@Vector((s['holds']['R'],0,0))]))
    angle=Vector(wrist-elbow).angle(Vector(center-wrist))
    row=dict(frame=n,cross=hits,hand_top=g[:,1].min(),hand_bottom=g[:,1].max(),head_top=h[:,1].min(),left=g[:,0].min(),right=g[:,0].max(),head_left=h[:,0].min(),head_right=h[:,0].max(),gap=min(h[:,0])-max(g[:,0]),wrist=wrist.tolist(),bend_deg=float(np.degrees(angle)))
    entries.append(row)
    if hits or n in (600,639,649,655,657,658,659,664,690,691):print(n,hits,*[round(row[k],1)for k in ('hand_top','hand_bottom','head_top','bend_deg')])
c.write(BASE/f'wrist01/eyes-{int(whip)}.json',entries)
