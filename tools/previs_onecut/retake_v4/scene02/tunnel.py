"""Bの投げ、3人の握り、腕と槍の世界変換を撮影用リグに焼く。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
sc=bpy.context.scene
render.metal(sc)
folder=OUT/'motion01'
import contact,huntqa
from throw import world,shot
from mathutils.bvhtree import BVHTree
from mathutils import geometry

def mesh_skin(arm,body):
    # 牙と鼻の領域を支配ウェイトと静止形状の両方から抽出。
    g=body.vertex_groups
    groups=np.full(len(g),-1)
    for i,sets in enumerate([['tripo::Head_2'],['tripo::Head_3','tripo::Head_4','tripo::Head_5','bone_18'],
             [k+str(j) for k in [LEGS[1],LEGS[3]]for j in (0,1,2)]]):
        for k in sets:groups[g[k].index]=i
    ids=np.array([groups[max(v.groups,key=lambda w:w.weight).group]if v.groups else -1 for v in body.data.vertices])
    xyz=np.empty((len(ids),3),'f')
    body.data.vertices.foreach_get('co',xyz.ravel())
    fwd=arm.data.bones[LEGS[1]+'0'].head_local-arm.data.bones[LEGS[0]+'0'].head_local
    fwd.z=0; fwd.normalize()
    left=U.cross(fwd)
    y=xyz@np.array(left)
    x=xyz@np.array(fwd)
    ids[(ids==0)&((np.abs(y-.032)<.057)|(x<.38))]=-1
    return ids


def near_plane(r):
    x,y=[math.tan(r['fov_'+n+'_rad']/2)*r['clip_m'][0]for n in ('x','y')]
    m=Matrix(r['camera_world'])
    return [m@Vector((i*x,j*y,-r['clip_m'][0])) for i,j in [(0,0),(-1,-1),(1,-1),(-1,1),(1,1)]]


def run(sc,take):
    cam=json.loads((take/'camera.json').read_text())['rows']
    sc.frame_set(541)
    arm=sc.objects['Armature']
    body=sc.objects[FUR].parent
    a,s,b,w=list(grip.actors(sc))[1]
    contact.prune(sc,{body,w})
    sc.frame_set(541)
    ids=mesh_skin(arm,body)
    graph=bpy.context.evaluated_depsgraph_get()
    tri=grip.faces(body.evaluated_get(graph))
    source=grip.faces(w)
    initial=grip.xyz(w,s)
    print('TOPOLOGY',len(tri),len(initial),[int(np.sum(ids==i))for i in range(3)],flush=True)
    masks=[tri[(ids[tri]==i).all(axis=1)]for i in range(3)]
    meshes=[]
    for faces in masks:
        subset,indices=np.unique(faces,return_inverse=True)
        meshes.append((subset,indices.reshape(-1,3)))
    rec=[]
    prior=None
    profiles={}
    phase_frames={round((552+1.1*k)*8)/8 for k in range(21)}
    for r in cam:
        f=r['frame']
        if not 405<=f<=757:continue
        pts=near_plane(r)
        data=dict(f=f,terrain_m=[ground(p)for p in pts])
        rec.append(data)
        if (515<=f<=577 or 726<=f<=753 or f%1==0):
            sc.frame_set(int(f),subframe=f%1)
            ev=body.evaluated_get(graph)
            xyz=contact.absolute(ev)
            if f in phase_frames:
                profiles[f]=np.stack((xyz@np.array(D),xyz[:,2]+24.),axis=1).astype("f")
            inverse=ev.matrix_world.inverted()
            if f<=595:
                distances=[]
                normals=[]
                for p in pts:
                    ok,q,n,j=ev.closest_point_on_mesh(inverse@p)
                    assert ok
                    d=inverse@p-q
                    distances.append((p-ev.matrix_world@q).length)
                    normals.append(float(n.dot(d)))
                # 面法線は凹凸や裏返った微小三角形で交互に変わるため内外判定には使わない。
                # 背後から連続して近面球が表面を横切らない下界を、実測距離と全頂点の移動から検査。
                radius=max((q-pts[0]).length for q in pts[1:])
                gap=distances[0]-radius
                data.update(surface_m=distances,normal_dot=normals,plane_lower_m=gap)
                if prior is not None:
                    pxyz,pcenter,pfloor,pradius=prior
                    travel=float(np.linalg.norm(xyz-pxyz,axis=1).max())+(pts[0]-pcenter).length+abs(radius-pradius)
                    data['linear_sweep_lower_m']=min(gap,pfloor)-.5*travel
                prior=xyz,pts[0],gap,radius
            if (520<=f<=544 and f%.25==0) or f%2==0:
                pairs=[(xyz[cols],idx)for cols,idx in meshes]
                data['ivory_vs_trunk']=huntqa.overlap(pairs[0],pairs[1])
                data['trunk_vs_foreleg']=huntqa.overlap(pairs[2],pairs[1])
            if 720<=f<=756.25:
                inv=np.array(s.matrix_world.inverted())
                local=xyz@inv[:3,:3].T+inv[:3,3]
                delta=np.maximum(np.abs(local[:,0])-1.096,0.)
                d=np.hypot(delta,np.linalg.norm(local[:,1:],axis=1))
                data['shaft_axis_m']=float(np.min(d))
                data['spear_vs_mammoth']=huntqa.overlap((initial,source),(local,tri)) if np.min(d)<.17 else 0
            if f%20==0:
                print('RANGE',f,flush=True)
                save(take/'near.json',rec)
    save(take/'near.json',rec)
    assert len(profiles)==21
    np.savez_compressed(folder/"profile_ret.npz",times=np.array(list(profiles)),points=np.array(list(profiles.values())),tri=tri)
    for key in ('terrain_m','surface_m','plane_lower_m','linear_sweep_lower_m','shaft_axis_m','spear_vs_mammoth','ivory_vs_trunk','trunk_vs_foreleg'):
        values=[(float(np.min(r[key])),r['f'])for r in rec if key in r]
        print('ENVELOPE',key,min(values),max(values),flush=True)
    # 全頂点の地表交差。弾道は放出までとは別で、手を離した重心の初速度から延長する。
    info=json.loads((folder/'cast.json').read_text())
    def distance(f):
        p,q=shot(f,Vector(info['initial']),Vector(info['v']))
        coords=(initial-np.array([s['holds']['R'],0,0]))@np.array(q.to_matrix()).T+np.array(p)
        gap=coords[:,2]+24
        index=np.where(gap<gap.min()+.035)[0]
        return min((ground(coords[i]),int(i),list(coords[i])) for i in index)
    lo,hi=756.,770.
    assert distance(lo)[0]>0 and distance(hi)[0]<0
    for i in range(23):
        m=(lo+hi)/2
        if distance(m)[0]<0:hi=m
        else:lo=m
    print('GROUND',hi,distance(hi),flush=True)
    save(take/'ballistic.json',dict(ground_f=hi,ground=distance(hi),last=distance(756),after_exposure=distance(756.25)))


run(sc,OUT/sys.argv[sys.argv.index('--')+1])
