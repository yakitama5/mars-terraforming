"""投擲中の肩、肘、手首を画面横方向から同時に見る検査専用カメラ。"""
import bpy,time
from mathutils import Vector
from runners import D,R,U
from throw import world
from timing import source
import grip


def views(sc,c,folder,samples):
    a,s,b,w=list(grip.actors(sc))[1]
    base=sc.camera
    camera=bpy.data.cameras.new('Side grip inspection')
    eye=bpy.data.objects.new(camera.name,camera)
    sc.collection.objects.link(eye)
    camera.lens=58
    camera.clip_start=.01
    camera.dof.use_dof=False
    rd=sc.render
    out=folder/'views'
    out.mkdir(exist_ok=True)
    try:
        sc.camera=eye
        for n in samples:
            f=source(n)
            sc.frame_set(int(f),subframe=f%1)
            elbow=world(a,'R_Forearm')
            hand=world(a,'R_Hand')
            ball=s.matrix_world@Vector((s['holds']['R'],0,0))
            center=(elbow+ball)/2
            for label,offset in [('side',1.91*R),('above',2.08*U)]:
                p=out/f'{n:04}-{label}.png'
                if p.with_suffix('.json').exists():
                    assert c.digest(p)==c.read(p.with_suffix('.json'))['sha256']
                    continue
                eye.location=center+offset
                eye.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
                rd.filepath=str(p)
                start=time.monotonic()
                assert 'FINISHED' in bpy.ops.render.render(write_still=True)
                dt=time.monotonic()-start
                c.write(p.with_suffix('.json'),dict(frame=n,source=f,sha256=c.digest(p),seconds=dt,
                        tracking='elbow + grip midpoint',view_offset=list(offset),
                        camera=[list(v) for v in eye.matrix_world],lens=camera.lens,
                        samples=sc.cycles.samples,mb=rd.motion_blur_shutter,
                        elbow=list(elbow),hand=list(hand),grip=list(ball)))
                print('SHOT',p.name,dt,flush=True)
    finally:sc.camera=base


def stride(sc,c,folder,samples):
    """投擲の比較に使う実距離の側面。各コマの走者の腰を中心にした全身を残す。"""
    a,s,b,w=list(grip.actors(sc))[1]
    base=sc.camera
    camera=bpy.data.cameras.new('Profile run')
    eye=bpy.data.objects.new(camera.name,camera)
    sc.collection.objects.link(eye)
    camera.lens=47
    camera.clip_start=.01
    camera.dof.use_dof=False
    rd=sc.render
    out=folder/'profile'
    out.mkdir(exist_ok=True)
    try:
        sc.camera=eye
        for n in samples:
            f=source(n)
            sc.frame_set(int(f),subframe=f%1)
            pelvis=world(a,'Waist')
            center=Vector((pelvis.x,pelvis.y,-22.98))
            offset=5.83*R
            p=out/f'{n:04}.png'
            if p.with_suffix('.json').exists():
                assert c.digest(p)==c.read(p.with_suffix('.json'))['sha256']
                continue
            eye.location=center+offset
            eye.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
            rd.filepath=str(p)
            start=time.monotonic()
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            dt=time.monotonic()-start
            c.write(p.with_suffix('.json'),dict(frame=n,source=f,sha256=c.digest(p),seconds=dt,
                    tracking='pelvis xy',view_offset=list(offset),
                    camera=[list(v) for v in eye.matrix_world],lens=camera.lens,
                    samples=sc.cycles.samples,mb=rd.motion_blur_shutter))
            print('SHOT',p.name,dt,flush=True)
    finally:sc.camera=base
