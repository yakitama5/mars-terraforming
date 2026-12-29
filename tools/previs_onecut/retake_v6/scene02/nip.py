"""同一指腹の三角形重心で、柄の表面までの近接面積と最短距離を測る。"""
import numpy as np
from mathutils import Vector
import bpy,grip,contact_check
from pad_check import millimeters
from timing import source


def inspect(sc):
    arm,s,b,w=list(grip.actors(sc))[1]
    hidden=[o for o in sc.objects if o.type in ('MESH','VOLUME','CURVE') and o not in (b,w) and not o.hide_viewport]
    for o in hidden:o.hide_viewport=True
    result=[]
    try:
        graph=bpy.context.evaluated_depsgraph_get()
        tree=contact_check.tree(grip.xyz(w,s),grip.faces(w))
        offset=s['holds']['R']
        masks={}
        for f in [639,655,685,*np.arange(687,688.26,.125)]:
            t=source(float(f))
            sc.frame_set(int(t),subframe=t%1)
            ev=b.evaluated_get(graph)
            p=grip.xyz(ev,s)
            if not masks:
                faces=grip.faces(ev)
                u=millimeters(p,offset)
                x,y,z=u[faces].mean(1).T
                radius=np.hypot(y,z)
                for axis,name in [(48,'index'),(16,'middle'),(-16,'ring'),(-44,'little')]:
                    masks[name]=faces[(abs(x-axis)<12)&(y>-12)&(z<-.8)&(radius<17.5)]
                thumb=(abs(x-47)<10)&(z>3)&(y>6)&(radius<16)
                masks['thumb']=faces[thumb]
                masks['palm']=faces[(abs(x)<74)&(z>=3)&(radius<17.5)&~thumb]
                masks['base']=faces[(abs(x)<74)&(z<3)&(y<=-12)&(radius<17.5)]
            record=dict(frame=float(f))
            for name,idx in masks.items():
                xyz=p[idx]
                c=xyz.mean(1)
                dist=np.array([tree.find_nearest(Vector(q))[3]for q in c])*1000
                a=.5*np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)*1.e6
                point=millimeters(c[[dist.argmin()]],offset)[0]
                record[name]=dict(closest_mm=float(dist.min()),under_half_mm2=float(a[dist<.5].sum()),
                    under_one_mm2=float(a[dist<1].sum()),nearest_point_mm=point.tolist())
            # 全ての近接三角形の重心を握りの初期座標でも追う。指先・掌の指定領域外も含む。
            xyz=p[faces]
            center=xyz.mean(1)
            near=(abs(center[:,0]-offset)<.085)&(np.linalg.norm(center[:,1:],axis=1)<.015)
            centers=center[near]
            dist=np.array([tree.find_nearest(Vector(q))[3] for q in centers])*1000
            close=dist<.5
            orig=u[faces[near][close]].mean(1)
            record['support']=dict(centers_mm=orig.round(3).tolist(),count=int(close.sum()))
            result.append(record)
    finally:
        for o in hidden:o.hide_viewport=False
    return result


def views(sc,c,folder):
    """槍の軸に追従し、親指球と離れていく末節を押さえる。"""
    from mathutils import Vector,Quaternion
    import time
    arm,s,b,w=list(grip.actors(sc))[1]
    saved=sc.camera
    camera=bpy.data.cameras.new('Pressure on the shaft')
    eye=bpy.data.objects.new(camera.name,camera)
    sc.collection.objects.link(eye)
    eye.parent=s
    camera.lens=58
    camera.clip_start=.01
    camera.dof.use_dof=False
    out=folder/'views'
    out.mkdir(exist_ok=True)
    try:
        sc.camera=eye
        rotation=Quaternion(Vector((1,0,0)),3.46)
        center=Vector((s['holds']['R'],0,0))
        delta=rotation@Vector((.11,.289,-.103))
        eye.location=center+delta
        eye.rotation_euler=(-delta).to_track_quat('-Z','Y').to_euler()
        for n in (687.125,687.50,687.875,688.):
            f=source(n)
            sc.frame_set(int(f),subframe=f%1)
            p=out/f'{n:08.3f}-palm.png'
            if p.with_suffix('.json').exists():
                assert c.digest(p)==c.read(p.with_suffix('.json'))['sha256']
                continue
            sc.render.filepath=str(p)
            start=time.monotonic()
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            elapsed=time.monotonic()-start
            c.write(p.with_suffix('.json'),dict(frame=n,source=f,sha256=c.digest(p),seconds=elapsed,
                   tracking=s.name,view_offset=list(delta),camera=[list(v)for v in eye.matrix_world],
                   lens=camera.lens,samples=sc.cycles.samples,mb=sc.render.motion_blur_shutter))
            print('SHOT',p.name,elapsed,flush=True)
    finally:sc.camera=saved
