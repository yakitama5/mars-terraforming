"""審査用の本光原画と別角度。検査用カメラを本編に流用しない。"""
import sys,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame04 import *
STILLS=[*range(16),16,18,22,24,26,27,28,29,30,31,34,36,42,49,56,65,72,76,87,100,111,115,121,130,136,145,157,164,168,
       174,176,179,182,186,191,196,198,205,207,215,230,250,257,269,270,275,289,293,294,307,308,311,313,316,
       345,381,411,438,450,490,494,495,500,510,511,520,530,545,559,570,574,575,585,595,600,610,620,629,630,633,634,635,636]
def lens(shot,n,group):
    sc=shot.sc
    if not hasattr(shot,'macro'):
        d=bpy.data.cameras.new('Inspection only')
        cam=bpy.data.objects.new('Study of the hands',d)
        sc.collection.objects.link(cam)
        shot.macro=cam
    sc.camera=cam=shot.macro
    d=cam.data
    d.clip_start=.003
    d.clip_end=400000.
    d.sensor_fit='HORIZONTAL'
    d.sensor_width=36.
    d.dof.use_dof=False
    hand=shot.sc.objects[RIG]
    tip=ROTATION.inverted()@(sc.objects['Pencil socket'].matrix_world.translation-LOCATION)
    p=ROTATION.inverted()@(hand.matrix_world@hand.pose.bones['R_Hand'].head-LOCATION)
    finger=ROTATION.inverted()@(hand.matrix_world@hand.pose.bones['R_Index3'].tail-LOCATION)
    grip=.29*p+.71*finger
    if group=='hands':pos,target,f=(-.544,.472,1.24),(.31,.488,.925),34.
    elif group=='jaw':pos,target,f=(.045,.102,1.208),(.328,.512,1.075),59.
    elif group=='eye':pos,target,f=(-.015,.108,1.34),(.38,.46,1.207),63.
    elif group=='thumb':pos,target,f=grip+Vector((-.233,.165,.018)),grip,57.
    elif group=='side':pos,target,f=grip+Vector((-.196,-.211,.015)),grip,49.
    elif group=='palms':pos,target,f=grip+Vector((-.14,.225,.21)),grip,49.
    elif group=='rear':pos,target,f=(.098,.974,1.163),(.318,.512,1.056),55.
    elif group=='point':pos,target,f=tip+Vector((-.098,-.137,.112)),tip+Vector((0,0,.011)),65.
    elif group=='lamp':pos,target,f=detail04.DESK[89]
    elif group=='wide':pos,target,f=(-.08,-.398,1.386),(.29,.465,.956),32.
    else:raise ValueError(group)
    cam.animation_data_clear()
    cam.location=room.space(pos)
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=ROTATION@(Vector(target)-Vector(pos)).to_track_quat('-Z','Y')
    d.lens=f
    # 持ち替えの拡大画は手指の並進だけを追う。露光幅・指の相対運動は本番と同じ。
    if group in ('thumb','palms','side','point'):
        for delta in (-.375,-.25,-.125,0.,.125,.25,.375):
            t=n+delta
            sc.frame_set(math.floor(t),subframe=t%1)
            if group=='point':
                shift=ROTATION.inverted()@(sc.objects['Pencil socket'].matrix_world.translation-LOCATION)-tip
            else:
                h=ROTATION.inverted()@(hand.matrix_world@hand.pose.bones['R_Hand'].head-LOCATION)
                g=ROTATION.inverted()@(hand.matrix_world@hand.pose.bones['R_Index3'].tail-LOCATION)
                shift=.29*h+.71*g-grip
            cam.location=room.space(Vector(pos)+shift)
            cam.keyframe_insert('location',frame=t)
        for fc in curves(cam.animation_data.action):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
        sc.frame_set(math.floor(n),subframe=n%1)
    sc.cycles.samples=16 if group=='hands'else 24
    sc.cycles.adaptive_min_samples=6
    shot.office.update()
    return dict(local=list(pos),target=list(target),lens=f,focus='all')
def take(sc,folder,spec):
    shot=Shot(sc,folder)
    if spec.startswith('test;'):
        import stage_test04
        stage_test04.test(shot,folder)
        spec=spec.split(';',1)[1]
    for entry in spec.split(';'):
        group,frames=entry.split(':')
        sub=folder/group
        sub.mkdir(exist_ok=True)
        if frames=='all':ns=STILLS
        elif '..'in frames:
            start,end=map(int,frames.split('..'))
            ns=range(start,end+1)
        else:ns=[float(r)if '.'in r else int(r)for r in frames.split(',')]
        for n in ns:
            path=sub/(f'{n:04}.png'if isinstance(n,int)else f'{n:06.1f}.png')
            record=path.with_suffix('.json')
            if path.exists()and record.exists():
                prev=read(record)
                assert prev['sha256']==sha(path)and prev['settings']==shot.config
                continue
            print('BEGIN_FRAME',group,n,flush=True)
            start=time.monotonic()
            row=shot.put(n,group)
            if shot.details:row.update(macro=lens(shot,n,group),samples=sc.cycles.samples,min_samples=sc.cycles.adaptive_min_samples)
            sc.render.filepath=str(path)
            assert sc.cycles.device=='GPU'and sc.cycles.denoising_use_gpu and not sc.cycles.use_light_tree
            assert not sc.render.use_persistent_data and sc.render.motion_blur_shutter==.5
            assert 'FINISHED'in bpy.ops.render.render(write_still=True)
            row.update(sha256=sha(path),seconds=time.monotonic()-start)
            dump(record,row)
            print('SHOT',group,n,round(row['seconds'],3),flush=True)
if __name__=='__main__':
    i=sys.argv.index('--')
    take(bpy.context.scene,Path(sys.argv[i+1]),sys.argv[i+2])
