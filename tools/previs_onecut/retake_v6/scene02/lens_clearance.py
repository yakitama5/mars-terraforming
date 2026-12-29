"""三脚の候補を比較。評価後の体表面までの最短距離と、画面の角度ごとの遮蔽を測る。"""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
import math
from footing import FUR,get_xyz,world
from grip import faces
import shot_path as rail
from tremor import shock

# 最初は oat04 の対照。以降は足の軌道の外側・鼻の進路の内側に収める。
POSITIONS=[(.014,-.770,.574,10.6,-6.6,25.65)]
POSITIONS.extend((x,y,z,az,el,mm)
    for x in (-.055,-.081,-.104,-.125,-.146)
    for y,z,az,el,mm in ((-.748,.574,10.6,-6.6,25.65),(-.67,.572,11.7,-7.6,25.0),
                        (-.606,.586,12.7,-8.4,24.6),(-.546,.582,13.9,-9.,23.8)))


def pose(optics):
    x,y,z,a,b,l=optics
    origin=rail.point(x,y,z)
    a,b=map(math.radians,(a,b))
    gaze=(rail.D*math.cos(a)+rail.R*math.sin(a))*math.cos(b)+rail.U*math.sin(b)
    q=gaze.to_track_quat('-Z','Y')
    rays=[q@Vector((((i+.5)/32-.5)*36/l,((j+.5)/18-.5)*20.25/l,-1.)) for j in range(18) for i in range(32)]
    return origin,gaze,rays


def compare(sc):
    body=sc.objects[FUR].parent
    hidden=[o for o in sc.objects if o!=body and not o.hide_viewport and o.type in ('MESH','VOLUME')]
    for o in hidden:o.hide_viewport=True
    sc.frame_set(535)
    graph=bpy.context.evaluated_depsgraph_get()
    tri=faces(body.evaluated_get(graph))
    candidates=[pose(p) for p in POSITIONS]
    records=[dict(pose=p,near=[],occlusion=[]) for p in POSITIONS]
    ticks=sorted(set(range(524*8,527*8+1))|set(range(534*8,538*8+1))|
                 set(range(530*8,543*8,4)))
    for tick in ticks:
        f=tick/8
        sc.frame_set(int(f),subframe=f%1)
        ev=body.evaluated_get(graph)
        xyz=world(get_xyz(ev.data.vertices),ev)
        # 近い体表を選択。三角形は元の頂点配列のまま、連続した面の節だけを再索引する。
        mask=(xyz[:,1]>-1.55)&(xyz[:,1]<2.35)&(xyz[:,2]<-21.84)
        subset=tri[mask[tri].any(axis=1)]
        ids,new=np.unique(subset,return_inverse=True)
        tree=BVHTree.FromPolygons(xyz[ids].tolist(),new.reshape(-1,3).tolist(),all_triangles=True)
        for r,(origin,gaze,rays) in zip(records,candidates):
            eye=origin+rail.U*shock(f)
            near=eye+gaze*.035
            closest=tree.find_nearest(near)[3]
            r['near'].append([f,closest])
            if f>=530 and tick%4==0:
                count=sum(tree.ray_cast(eye+d*.035,d,3.75)[0] is not None for d in rays)
                r['occlusion'].append([f,count/len(rays)])
    for o in hidden:o.hide_viewport=False
    for r in records:
        r['minimum']=min(r['near'],key=lambda p:p[1])
        occ=dict(r['occlusion'])
        step=max(abs(occ[f]-occ[f-1]) for f in range(531,542))
        contact=occ[541.]
        r.update(step=step,contact=contact)
        # 手前通過の1コマごとの変化を抑えつつ、踏み込みが画面中央に十分残る位置を優先。
        r['score']=step+max(0,occ[536]-.24)*1.2+abs(contact-.49)*.27-.9*r['minimum'][1]
    available=[r for r in records if r['minimum'][1]>.055 and .20<r['contact']<.82]
    if not available:raise RuntimeError([(r['minimum'],r['contact'])for r in records])
    best=min(available,key=lambda r:r['score'])
    return dict(chosen=best['pose'],criterion='minimum > 55 mm, coverage 20-82%, minimum score',
                grid=[32,18],count=len(ticks),records=records)


def inspect(sc):
    # 毛も含む各評価メッシュの面を、撮影時の近面と直接交差判定。
    fur=sc.objects[FUR]
    bodies=(fur.parent,fur,sc.objects['Wool undercoat'],sc.objects['Ankle wool'])
    hidden=[o for o in sc.objects if o not in bodies and o.type in ('MESH','VOLUME') and not o.hide_viewport]
    for o in hidden:o.hide_viewport=True
    sc.frame_set(536)
    graph=bpy.context.evaluated_depsgraph_get()
    topology={o:faces(o.evaluated_get(graph)) for o in bodies}
    results=[]
    for stamp in range(535,538):
        for dt in (-.25,-.125,0,.125,.25):
            t=stamp+dt
            sc.frame_set(int(t),subframe=t%1)
            cam=sc.camera
            d=cam.data.clip_start
            x=d*18./cam.data.lens
            y=x*9/16
            plane=BVHTree.FromPolygons([(-x,-y,-d),(x,-y,-d),(x,y,-d),(-x,y,-d)],[(0,1,2),(0,2,3)],all_triangles=True)
            counts={}
            for obj in bodies:
                ev=obj.evaluated_get(graph)
                m=np.array(cam.matrix_world.inverted()@ev.matrix_world,dtype='f')
                p=get_xyz(ev.data.vertices)@m[:3,:3].T+m[:3,3]
                tri=topology[obj]
                # 面の3頂点が全て同じ側にある場合のみ除外。
                c=p[:,2]+d
                tri=tri[(c[tri[:,0]]*c[tri[:,1]]<=0)|(c[tri[:,0]]*c[tri[:,2]]<=0)]
                for axis,radius in enumerate((x,y)):
                    u=p[tri,axis]
                    tri=tri[(u.min(1)<=radius)&(u.max(1)>=-radius)]
                hits=0
                if len(tri):
                    ids,rev=np.unique(tri,return_inverse=True)
                    surface=BVHTree.FromPolygons(p[ids].tolist(),rev.reshape(-1,3).tolist(),all_triangles=True)
                    hits=len(plane.overlap(surface))
                counts[obj.name]=dict(triangles=len(topology[obj]),candidates=len(tri),hits=hits)
            results.append(dict(frame=stamp,offset=dt,surfaces=counts))
    for o in hidden:o.hide_viewport=False
    return results


def side(sc,folder,c):
    """三脚から見えない側の穂と表皮を側方の正投影で検査する。"""
    import time
    folder=folder/'side'
    folder.mkdir(exist_ok=True)
    base=sc.camera
    camera=bpy.data.cameras.new('Forefoot gauge')
    gauge=bpy.data.objects.new('Forefoot gauge',camera)
    sc.collection.objects.link(gauge)
    camera.type='ORTHO'
    camera.ortho_scale=1.65
    camera.clip_start=.01
    eye=Vector((-.78,.15,.084))
    center=sc.objects['Wild oat'].location+Vector((0.,0.,.38))
    gauge.location=center+eye
    gauge.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    sc.camera=gauge
    try:
        for t in range(537,546 if (folder.parent/"support.json").exists() else 543):
            p=folder/f'{t:04}.png'
            meta=p.with_suffix('.json')
            if meta.exists():
                assert c.digest(p)==c.read(meta)['sha256']
                continue
            sc.frame_set(t)
            sc.render.filepath=str(p)
            start=time.monotonic()
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            elapsed=time.monotonic()-start
            c.write(meta,dict(frame=t,camera=[list(r)for r in gauge.matrix_world],
                width=camera.ortho_scale,seconds=elapsed,sha256=c.digest(p)))
            print('SHOT',p.name,elapsed,flush=True)
    finally:
        sc.camera=base
