"""足裏と胴を含む評価メッシュで倒伏後の10分の1秒を再検査。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from bedding import *
from lodgings import relax
from footing import FUR,get_xyz,world
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from grip import faces

def verify():
    r=read(BASE/'branch02/root-3694-121.json')
    stem=np.load(EARTH/'stem.npz')
    xyz=stem['xyz']*SCALE
    root=np.asarray(r['root'])
    rest=support(xyz,root,r['azimuth'])
    rows={q['frame']:q for q in r['rows']}
    cams={r['frame']:r for r in read(BASE/'oat08/trajectory.json')['rows']}
    out=BASE/'branch04'
    out.mkdir(exist_ok=True)
    sc=c.bpy.context.scene
    body=sc.objects[FUR].parent
    for o in sc.objects:
        if o.type in ('MESH','VOLUME','CURVE') and o!=body:o.hide_viewport=True
    graph=c.bpy.context.evaluated_depsgraph_get()
    tri=faces(body.evaluated_get(graph))
    records=[]
    for k in range(539*8,547*8+1):
        t=k/8
        p=relax(xyz,root,r['azimuth'],rows[min(t,543)]['curve'],t,rest)
        info=report(p,xyz,root)
        sc.frame_set(int(t),subframe=t%1)
        o=body.evaluated_get(graph)
        skin=world(get_xyz(o.data.vertices),o)
        near=tri[(np.linalg.norm(skin-root,axis=1)<1.)[tri].any(axis=1)]
        ids,new=np.unique(near,return_inverse=True)
        tree=BVHTree.FromPolygons(skin[ids].tolist(),new.reshape(-1,3).tolist(),all_triangles=True)
        hits=len(tree.overlap(BVHTree.FromPolygons((p+root).tolist(),stem['faces'].tolist(),all_triangles=True)))
        cam=cams[t]
        local=(p+root-cam['position'])@np.array(Quaternion(cam['quaternion']).to_matrix())
        px=np.array([427.,240.])+local[:,:2]/(-local[:,2:])*cam['lens']*854/36*np.array([1,-1])
        pct=np.mean(np.all((px[288:]>=0)&(px[288:]<np.array([854,480])),axis=1))
        info.update(frame=t,hits=hits,pixel=px[282:288].mean(axis=0).tolist(),bounds=np.percentile(px[288:],[.3,99.7],axis=0).tolist(),in_frame=float(pct),max_z=float(p[:,2].max()))
        records.append(info)
        if not k%4 or hits:print(t,hits,info['contact_count'],round(info['tip_mm'],2),np.round(info['ear_mm'],2),np.round(info['pixel'],1),round(pct,3))
    c.write(out/'support.json',dict(rows=records,solver=c.digest(pathlib.Path(__file__).with_name('lodgings.py')),plane=c.digest(pathlib.Path(__file__).resolve().parents[1]/'design/support_plane.py')))
    assert all(not q['hits']and q['ear_mm'][0]>.02 for q in records)
if __name__=='__main__':verify()
