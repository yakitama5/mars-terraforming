"""I01の撮影データをそのまま使い、同じセッションでI02の材質・光だけを差し替える。"""
from pathlib import Path
import time
import shutil


def store(c):
    hold={}
    fields=c.fields.Fields
    optics=c.look.optics
    foot=c.footing.prepare
    def prepare(sc,field):
        qa,saved=foot(sc,field)
        hold['arrays']=[(data,original,data.copy()) for data,original in saved]
        hold['fields']=field
        return qa,saved
    def setup(sc):
        hold['grain']=optics(sc)
        return hold['grain']
    c.footing.prepare=prepare
    c.look.optics=setup
    return hold


def daylight_set(sc,initial,c,command,hold):
    import daylight
    name,frames=command.split(':')
    frames,sep,angles=frames.partition('@')
    assert name.isidentifier()
    dest=initial.parent/name
    (dest/'frames').mkdir(exist_ok=True,parents=True)
    cfg=c.read(initial/'take.json')
    cfg['stages']='12'
    cfg['parent']=initial.name
    for p in (Path(__file__),Path(daylight.__file__),Path(daylight.coat.__file__),Path(__file__).with_name('contact_check.py')):cfg['scripts'][p.name]=c.digest(p)
    if name=='sun05':
        import pelage
        src=Path(pelage.__file__)
        cfg['scripts'][src.name]=c.digest(src)
    if (dest/'take.json').exists():assert cfg==c.read(dest/'take.json')
    c.write(dest/'take.json',cfg)
    for f in initial.iterdir():
        if f.suffix in ('.py','.json') and f.name not in ('take.json','changes.json'):
            shutil.copyfile(f,dest/f.name)
    for p in (Path(__file__),Path(daylight.__file__),Path(daylight.coat.__file__),Path(__file__).with_name('contact_check.py')):shutil.copyfile(p,dest/p.name)
    notes=c.read(initial/'changes.json')
    notes.update(stages='12',surface=daylight.install(sc))
    if name=='sun05':
        notes['surface']['locks']=pelage.install(sc)
        shutil.copyfile(src,dest/src.name)
    c.write(dest/'changes.json',notes)
    print('READY',dest,flush=True)
    for n in map(int,frames.split(',')):
        assert 371<=n<=705
        f=c.source(n)
        path=dest/f'frames/{n:04}.png'
        meta=path.with_suffix('.json')
        if meta.exists():
            assert c.digest(path)==c.read(meta)['sha256']
            continue
        print('BEGIN_FRAME',n,f,flush=True)
        start=time.monotonic()
        for data,original,new in hold['arrays']:data[:]=original if f>=620 else new
        hold['fields'].update(sc,int(f))
        pose=c.camera_trace.sample(sc,f,756,360)
        prior=[(o,o.hide_render,o.hide_viewport) for o in sc.objects]
        c.hunt.cull(sc,f)
        hold['grain'](n+360)
        sc.render.filepath=str(path)
        assert 'FINISHED' in c.bpy.ops.render.render(write_still=True)
        for o,r,v in prior:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        row=dict(frame=n,source=f,camera=pose,sha256=c.digest(path),seconds=time.monotonic()-start,
            origin='scene02',settings=c.digest(dest/'settings.json'),actual_frame=sc.frame_current_final,
            log=str(initial/'cycles.log'))
        assert abs(row['actual_frame']-f)<.0001
        c.write(meta,row)
        print('SHOT',n,row['seconds'],row['actual_frame'],flush=True)
    if sep:
        import contact_check
        marks=contact_check.times()
        c.write(dest/'grip.json',contact_check.measure(sc,marks))
        if angles:contact_check.views(sc,c,dest,list(map(int,angles.split(','))))
