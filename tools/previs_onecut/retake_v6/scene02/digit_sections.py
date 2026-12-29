"""I03e 爪床から末節の先まで各5断面で接線の折れを測定（Blender CPU）。"""
from pathlib import Path
import sys
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
from footing import get_xyz
import grip

out=BASE/('press06' if 'press06' in sys.argv else 'press05')
prior='--prior' in sys.argv
if prior:
    # 撮影当時の形状処理だけを読む。出力済みの計測ファイルには上書きしない。
    sys.path.insert(0,str(HERE.parent))
    sys.path.insert(0,str(BASE/'grip04'))
    import press
    sc=c.bpy.context.scene
    arm,staff,body,wood=list(grip.actors(sc))[1]
    press.polish(sc)
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
    m=np.array((body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g).inverted())
    p=(get_xyz(body.data.vertices)@m[:3,:3].T+m[:3,3]+[.18,0,0])*1000
    faces=grip.faces(body)
else:
    data=np.load(out/'points.npz')
    p,faces=data['points'],data['faces']
x,y,z=p.T
near=(abs(x)<73)&(abs(y)<61)&(z>-44)&(z<68)
idx,tri=np.unique(faces[near[faces].all(1)],return_inverse=True)
tree=BVHTree.FromPolygons(p[idx].tolist(),tri.reshape(-1,3).tolist(),all_triangles=True)
result={}
for name,axis,roll in [('index',48.52,.015),('middle',16.86,.145)]:
    center=[20*np.cos(roll)+12*np.sin(roll),20*np.sin(roll)-12*np.cos(roll)]
    sections=[]
    for offset in (-6,-3,0,3,6):
        start=Vector((axis+offset,*center))
        pts=[]
        for a in np.deg2rad(np.arange(-20,101,5)):
            hit=tree.ray_cast(start,Vector((0,np.cos(a),np.sin(a))),22)[0]
            assert hit is not None
            pts.append(list(hit)[1:])
        dy,dz=np.diff(pts,axis=0).T
        turn=np.rad2deg(np.diff(np.unwrap(np.arctan2(dz,dy))))
        sections.append(dict(offset_mm=offset,points_mm=pts,turn_deg=turn.tolist()))
    a=np.array([v['turn_deg'] for v in sections])
    result[name]=dict(sections=sections,min_turn=float(a.min()),max_turn=float(a.max()),
                      p95_abs_turn=float(np.percentile(abs(a),95)),inverted_steps=int((a<-.5).sum()))
    print(name,{k:v for k,v in result[name].items() if k!='sections'})
region=(abs(x)<69)&(abs(y)<72)&(abs(z-80)<1.5)
result['wrist_span_mm']=np.ptp(p[region],axis=0).tolist()
c.write(out/('section04.json' if prior else 'section06.json' if out.name=='press06' else 'section05.json'),result)
