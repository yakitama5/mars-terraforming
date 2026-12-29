"""同じ Blender セッションで whip04 と肩補正を比較。肌と指は finger_lab と同じ評価経路を再利用。"""
import sys,runpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
from runners import actors
import grip,biceps,whip,extension
from throw import world
from timing import source
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from footing import get_xyz
import numpy as np

out=BASE/sys.argv[-1]
sc=c.bpy.context.scene
a,s,body,wood=list(grip.actors(sc))[1]
socket,_,guides=actors(sc)[2][2]['R']
files=['extension','extension_lab','whip','coil','transfer','follow','casting','press','crease','biceps','finger_lab']
versions={k+'.py':c.digest(HERE/(k+'.py')) for k in files}
c.write(out/'versions.json',versions)

def sample():
    rows=[]
    for k in range(-208,209):
        f=688+k/64
        t=source(f)
        sc.frame_set(int(t),subframe=t%1)
        row=dict(frame=f,grip=list(s.matrix_world@Vector((s['holds']['R'],0,0))),
                 shaft=list(s.matrix_world.to_quaternion()),socket=list((s.matrix_world@socket).translation),
                 guide=list(guides[2].location))
        for key,name in zip(('shoulder','elbow','wrist','head','chest','collar','neck','support'),
                            ('R_Upperarm','R_Forearm','R_Hand','Head','Spine02','R_Clavicle','NeckTwist01','L_Foot')):
            row[key]=list(world(a,name))
            row[key+'_q']=list((a.matrix_world@a.pose.bones[name].matrix).to_quaternion())
        rows.append(row)
    return rows


def region(names):
    groups={body.vertex_groups[n].index for n in names}
    assert groups
    return np.array([sum(g.weight for g in v.groups if g.group in groups)>.65 for v in body.data.vertices])


def skin():
    names=[g.name for g in body.vertex_groups]
    arm=[k for k in names if k.startswith(('R_Upperarm','R_Forearm','R_Hand'))]
    head=[k for k in names if 'Head' in k or 'Neck' in k]
    print('REGION',arm,head,flush=True)
    from underfur import scalar
    exposed=scalar(body.data,'Arm only')>.9
    pelt=scalar(body.data,'Pelt only')>.9
    lower=region(['R_Forearm','R_Hand'])
    graph=c.bpy.context.evaluated_depsgraph_get()
    faces=grip.faces(body)
    regions=[]
    for mask in map(region,(arm,head)):
        tris=faces[mask[faces].all(axis=1)]
        idx,local=np.unique(tris,return_inverse=True)
        regions.append((idx,local.reshape(-1,3).tolist(),tris))
    extra=[]
    for f in np.arange(685.,691.0625,.0625):
        t=source(float(f))
        sc.frame_set(int(t),subframe=t%1)
        pts=get_xyz(body.evaluated_get(graph).data.vertices)*1000
        fore,head=[BVHTree.FromPolygons(pts[idx].tolist(),mapping,all_triangles=True)for idx,mapping,_ in regions]
        pairs=np.asarray(fore.overlap(fore),dtype=int).reshape(-1,2)
        i,j=pairs[pairs[:,0]<pairs[:,1]].T
        tri=regions[0][2]
        valid=~(tri[i,:,None]==tri[j,None,:]).any(axis=(1,2))
        i,j=i[valid],j[valid]
        gap=np.linalg.norm(pts[tri[i,:,None]]-pts[tri[j,None,:]],axis=3).min(axis=(1,2))
        pairs=np.c_[tri[i[gap>.001]],tri[j[gap>.001]]]
        extra.append(dict(frame=float(f),self_hits=len(pairs),head_hits=len(fore.overlap(head)),
                          fore_hits=int(lower[pairs].all(1).sum()),pelt_hits=int(pelt[pairs].all(1).sum()),
                          exposed_hits=int(exposed[pairs].all(1).sum()),pairs=pairs.tolist()))
    return extra


original=whip.install
def compare(scene):
    original(scene)
    body.hide_viewport=wood.hide_viewport=True
    try:
        c.write(out/'before.json',sample())
        c.write(out/'extension.json',extension.install(scene))
        c.write(out/'after.json',sample())
    finally:body.hide_viewport=wood.hide_viewport=False


attach=biceps.attach
def assess(*args):
    result=attach(*args)
    c.write(out/'separation.json',skin())
    return result

whip.install=compare
biceps.attach=assess
sys.argv[-1:-1]=['--whip','--crease']
try:
    runpy.run_path(str(HERE/'finger_lab.py'),run_name='__main__')
    assert all(c.digest(HERE/k)==h for k,h in versions.items())
    c.write(out/'scripts.json',{**c.read(out/'scripts.json'),**versions})
finally:
    whip.install=original
    biceps.attach=attach
