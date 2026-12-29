"""走路前方の空を横切る物体を、撮影時の原カメラから再測定する。画像の変更はしない。"""
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode=True
script=Path(__file__).resolve()
sys.path.insert(0,str(script.parents[1]/'scene02'))
import capture as c
import numpy as np
from mathutils import Vector


def sample(sc,f,n):
    sc.frame_set(math.floor(f),subframe=f%1)
    graph=c.bpy.context.evaluated_depsgraph_get()
    cam=sc.camera
    eye=cam.matrix_world.copy()
    view=eye.inverted()
    mm=cam.data.lens
    focal=854*mm/36
    near=cam.data.clip_start
    candidates=[]
    # 配置された株の原点から空に届く可能性のあるものを絞り、実頂点を投影。
    counts={}
    for inst in graph.object_instances:
        obj=inst.object
        if obj.type not in ('MESH','VOLUME','CURVES','CURVE'):continue
        world=inst.matrix_world.copy()
        m=view@world
        center=m.translation
        if inst.is_instance:
            if center.length>2.8:continue
            counts[obj.name]=counts.get(obj.name,0)+1
        if obj.hide_render and not inst.is_instance:continue
        bbox=[m@Vector(q)for q in obj.bound_box]
        if any(test(b)for b,test in [
            (bbox,lambda pts:all(p.z>-.034 for p in pts)),
            (bbox,lambda pts:all(p.z<-1.6 for p in pts)),
            (bbox,lambda pts:all(p.y<0. for p in pts)),
            (bbox,lambda pts:all(p.x<-.4 for p in pts))]):continue
        label=inst.parent.name if inst.parent else obj.name
        entry=dict(object=obj.name,origin=list(world.translation),parent=label,eye=list(center),
                   instance=bool(inst.is_instance),kind=obj.type,transform=[list(q)for q in world])
        if obj.type=='MESH':
            vert=obj.data.vertices
            pts=np.empty((len(vert),3),'f')
            vert.foreach_get('co',pts.ravel())
            mat=np.asarray(m,dtype='f')
            q=pts@mat[:3,:3].T+mat[:3,3]
            q=q[(-q[:,2]>=near)&(-q[:,2]<1.6)&(q[:,1]>=0)]
            if not len(q):continue
            px=[427,240]+q[:,:2]*[focal,-focal*480*16/(9*854)]/(-q[:,2:])
            seen=(px[:,0]>=0)&(px[:,0]<854)&(px[:,1]>=0)&(px[:,1]<240)
            if not seen.any():continue
            on_screen=px[seen]
            entry.update(vertices=int(seen.sum()),bounds=[on_screen.min(0).tolist(),on_screen.max(0).tolist()],
                         distance=[float(np.min(-q[seen,2])),float(np.max(-q[seen,2]))])
        candidates.append(entry)
    print('NEAR',n,len(candidates),[v['object'] for v in candidates][:15],flush=True)
    return dict(f=f,n=n,position=list(eye.translation),lens=mm,counts=counts,objects=candidates)


def main():
    sc=c.bpy.context.scene
    root=script.parents[2]/'assets/v5_retake_assets'
    assert Path(os.environ['MARS_SERIAL_LOCK'])==root/'cycles.lock'
    cfg=c.read(root/'scene02/gate04/settings.json')
    assert c.digest(Path(c.bpy.data.filepath))==cfg['source']
    assert all(c.digest(c.HERE/k)==v for k,v in cfg['scripts'].items())
    rd=sc.render
    rd.resolution_x,rd.resolution_y,rd.resolution_percentage=854,480,100
    rd.pixel_aspect_x,rd.pixel_aspect_y=1,854*9/(480*16)
    c.shot_path.PathCurve=c.lens.Lens
    c.shot_path.make(sc)
    c.shot_path.rims(sc)
    c.relight.configure(sc,'chosen')
    c.camera_c1.restore(sc.camera,c.read(c.V4/'handoff.json')['handles'],756)
    field=c.fields.Fields(sc)
    c.look.optics(sc)
    c.lens.seed(sc)
    _,saved=c.footing.prepare(sc,field)
    for data,orig in saved:data[:]=orig
    tracks=[]
    samples=[(613,t)for t in (0.,-.25,.25)]+[(n,0.)for n in (612,614,611,615)]
    for n,offset in samples:
        f=c.source(n)
        field.update(sc,int(f))
        pose=c.camera_trace.sample(sc,f,756,360)
        ref=c.read(root/f'scene02/preview01/frames/{n:04}.json')['camera']
        assert pose['camera_world']==ref['camera_world'] and pose['lens_mm']==ref['lens_mm']
        tracks.append(sample(sc,f+offset,n))
    c.write(root/'qa/daily/clean-chase/nearfield.json',dict(script=c.digest(script),samples=tracks))


if __name__=='__main__':main()
