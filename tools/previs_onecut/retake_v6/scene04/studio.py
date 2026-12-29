"""原板を読み、v5の時計を保持したまま書斎内を段階別に改修する。"""
import sys,os,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
OUT=BASE/'assets/v6_retake_assets'
assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
sys.dont_write_bytecode=True
sys.path[:0]=list(map(str,[HERE,BASE/'retake_v5/scene04',BASE/'retake_v4/scene04',OUT/'reference/kit']))
import bpy,numpy as np
import fixed04,frame04,still04
sys.path.insert(0,str(HERE))
from basis04 import sha,read,dump
from timing04 import START,OVERHEAD,source,END
from mathutils import Vector
from frame04 import ROTATION,LOCATION,BODY,RIG

def audit(shot,folder):
    shot.put(325)
    with (folder/'objects.txt').open('w') as report:
        for col in shot.study.collections:
            for o in col.objects:
                if o.type!='MESH':continue
                box=np.array([ROTATION.inverted()@(o.matrix_world@Vector(v)-LOCATION) for v in o.bound_box])
                print(o.name,o.parent.name if o.parent else '',len(o.data.vertices),box.min(0).round(4),box.max(0).round(4),[m.name for m in o.data.materials if m],[m.type for m in o.modifiers],file=report)
        ob=shot.sc.objects[BODY]
        print(ob.name,ob.data.shape_keys,[g.name for g in ob.vertex_groups],file=report)
        for b in shot.sc.objects[RIG].pose.bones:
            rig=shot.sc.objects[RIG]
            print(b.name,b.rotation_mode,*[tuple(round(x,4) for x in ROTATION.inverted()@(rig.matrix_world@v-LOCATION)) for v in (b.head,b.tail)],file=report)

def rail(shot,folder):
    # serial が取得済みの両方のロックを確認し、旧版はカメラ関数だけ使う。
    import importlib.util
    spec=importlib.util.spec_from_file_location('v5cam',BASE/'retake_v5/scene04/expose.py')
    module=importlib.util.module_from_spec(spec)
    prior=os.environ['MARS_SERIAL_LOCK']
    try:
        os.environ['MARS_SERIAL_LOCK']=os.environ['MARS_LEGACY_LOCK']
        spec.loader.exec_module(module)
    finally:
        os.environ['MARS_SERIAL_LOCK']=prior
    return module.build(shot,folder)

def numbers(spec):
    for token in spec.split(','):
        if '..' in token:
            a,b=map(int,token.split('..'))
            yield from range(a,b+1)
        else:yield int(token)

def cuff_view(shot,f,group):
    # 右肘から前腕までが見える窓側。原板との比較用に別角度を固定。
    sc=shot.sc
    if not hasattr(shot,'cuff_cam'):
        data=bpy.data.cameras.new('Elbow optic')
        data.lens=55
        data.clip_start=.005
        data.dof.use_dof=False
        shot.cuff_cam=bpy.data.objects.new('Elbow only',data)
        sc.collection.objects.link(shot.cuff_cam)
    c=sc.camera=shot.cuff_cam
    target=Vector((.34,.666,.968) if f>=300 else (.453,.65,.865))
    pos=target+Vector((-.34,.192,.493))
    c.data.lens=55.
    if group=='rose':
        target=Vector((-.373,.328,.796))
        pos=target+Vector((-.049,-.120,.141))
        c.data.lens=36.
    if group=='neck':
        target=Vector((-.731,.568,1.071))
        pos=target+Vector((.079,-.068,-.069))
        c.data.lens=47.
    if group=='handle':
        target=Vector((-.792,.390,.834))
        pos=target+Vector((-.059,-.17,.018))
        c.data.lens=45.
    if group=='trace':
        target=Vector((.126,.418,.7826))
        pos=target+Vector((.026,-.044,.284))
        c.data.lens=43.
    if group=='gauge':
        target=Vector((-.752,.235,.796))
        pos=target+Vector((-.046,-.324,.119))
        c.data.lens=41.
    if group=='bench':
        target=Vector((-.639,.084,.785))
        pos=target+Vector((-.047,-.213,.36))
        c.data.lens=38.
    if group=='scribe':
        target=Vector((.126,.418,.783))
        pos=target+Vector((-.121,.137,.148))
        c.data.lens=39.
    c.location=LOCATION+ROTATION@pos
    c.rotation_mode='QUATERNION'
    c.rotation_quaternion=ROTATION@(target-pos).to_track_quat('-Z','Y')
    shot.office.update()
    return dict(local=list(pos),target=list(target),lens=c.data.lens)

def shoot(shot,folder,level,spec):
    from timing04 import camera_sample
    from rail04 import curves
    import projection,camera_trace
    sc=shot.sc
    assert 4<=level<=7
    sources=[Path(__file__),BASE/'retake_v5/scene04/timing04.py',BASE/'retake_v5/scene04/expose.py']
    shot.fasten=folder.name not in ('walnut01','walnut02','walnut03','walnut04','walnut05','walnut06','walnut07',
                'night01','night02','night03','night04','night05','gesture01','standcontrol','rulercontrol')
    shot.instrument=folder.name not in ('walnut08','night06','gesture02','compasscontrol','handlecontrol')
    if level>=5:
        if shot.instrument:sources.append(HERE/'compass04.py')
        if shot.fasten:
            sources.extend([HERE/'joint04.py',HERE/'islands04.py',HERE/'straightedge.py',OUT/'scene04/walnut07/squareseat.json',OUT/'scene04/ruler_stamp.png',HERE/'opaline.py'])
        sources.extend([HERE/'joinery.py',HERE/'walnut.py',OUT/'scene04/walnut.png',OUT/'scene04/marks.json',OUT/'reference/kit/craft.py'])
        from joinery import dress
        if not getattr(shot,'walnut',False):
            dress(shot)
            shot.walnut=True
        from joinery import finish_cup
        if folder.name=='walnut03':
            finish_cup(shot,control=True)
        elif folder.name not in ('walnut01','walnut02','night01'):
            finish_cup(shot)
            if folder.name not in ('walnut04','night02'):
                from fitdesk import place
                sources.append(HERE/'fitdesk.py')
                if folder.name not in ('walnut05','night03','rulercontrol'):
                    sources.extend([HERE/'slider.py',HERE/'graduation.py',OUT/'scene04/graduations.json'])
                    sources.extend(OUT/f'scene04/rule_{part}.png'for part in ('fixedA','fixedD','moving'))
                if not getattr(shot,'placed',False):
                    place(shot,folder)
                    shot.placed=folder.name not in ('rulercontrol','standcontrol')
                if folder.name not in ('rulercontrol','standcontrol','walnut05','walnut06','night03','night04'):sources.append(HERE/'seattools04.py')
    if level>=5:
        from bindings04 import bind
        bind(shot)
        sources.extend([HERE/"bindings04.py",HERE/"volumes04.py"])
        from vellum import mount
        mount(shot)
        sources.append(HERE/'vellum.py')
    if level>=6:
        sources.extend(HERE/file for file in ('lighting.py','opaline.py','opalineJ.py','shadeJ.py','glassmap.py','sections.py','ferrule.py','pullK.py'))
        from lighting import night
        if not getattr(shot,'lit',False):night(shot,folder)
        if folder.name not in ('night01','night02'):
            from portraitlight import relight
            sources.append(HERE/'portraitlight.py')
            if not getattr(shot,'lit',False):relight(shot)
            shot.lit=True
    if level>=7:
        sources.extend(HERE/file for file in ('acting.py','guide04.py','guide_blade.py','ready07.py','ready08.py','repose08.py','fingertip.py','candidate.py','rehearsal.py','actorprobe.py','turnback.py','tailoring.py','leadmark.py'))
        sources.extend([OUT/'scene04/turnbackF.npz',OUT/'scene04/motion07/report.json',OUT/'scene04/motion08/report.json',HERE/'input08.json',OUT/'atmosphere/room.json'])
        sources.extend([HERE.parent/'master/blocker.py',HERE.parent/'master/occupied.py',OUT/'atmosphere/room.dylib'])
        if folder.name=='gesture05R':
            from acting import performance
        else:
            sources.extend(HERE/k for k in ('acting09.py','release09.py','turnback09.py','ready09.py','input09.json'))
            sources.append(OUT/'scene04/motion09/report.json')
            sources.append(HERE/'motion10View.py')
            if folder.name in ('gesture06','gesture06R'):
                from acting09 import performance
            else:
                sources.extend(HERE/k for k in ('motion10Act.py','motion10Pose.py','motion10Ink.py','motion10Pressure.py','motion10Ready.py'))
                sources.extend(OUT/'scene04/motion10'/k for k in ('input.json','report.json'))
                if folder.name in ('gesture07','gesture07R'):
                    from motion10Act import performance
                else:
                    sources.extend(HERE/k for k in ('motion11Act.py','motion11Pose.py','motion11Film.py','motion11Ready.py'))
                    sources.extend(OUT/'scene04/motion11'/k for k in ('input.json','report.json','face.npz'))
                    if folder.name in ('gesture08','gesture08R'):
                        from motion11Film import performance
                    else:
                        sources.extend(HERE/k for k in ('motion12Act.py','motion12Pose.py','motion12Film.py','motion12Ready.py'))
                        sources.extend(OUT/'scene04/motion12'/k for k in ('input.json','report.json','face.npz'))
                        from motion12Film import performance
        performance(shot)
        # 旧版の演技と接触を保持したまま、両手の指節だけ別の皮膚と爪にする。
        if performance.__module__=='motion12Film' and folder.name not in ('gesture09','gesture09R'):
            from nail_bed import dress
            sources.append(HERE/'nail_bed.py')
            dress(sc)
            print('VERIFIED nail_bed',sha(HERE/'nail_bed.py'),flush=True)
        import dimension
        sources.append(HERE/'dimension.py')
        dimension.install(sc)
    manifest=folder/'recipe.json'
    recipe=dict(take=folder.name,level=level,sources={str(p.relative_to(BASE)):sha(p)for p in sources},
                config=shot.config,output_frames=END,preview=shot.preview)
    code=folder/'code'
    code.mkdir(exist_ok=True)
    for p in sources:
        if p.parent!=HERE:continue
        target=code/p.name
        if target.exists():assert sha(target)==sha(p)
        else:target.write_bytes(p.read_bytes())
    if manifest.exists():assert read(manifest)==recipe
    else:dump(manifest,recipe)
    camera=None
    exposure,=[fc for fc in curves(sc.animation_data.action) if fc.data_path=='view_settings.exposure']
    for part in spec.split(';'):
        group,frames=part.split(':')
        assert group in ('frames','repeat','jaw','rear','point','hands','side','palms','thumb','wide','lamp','cuff','scribe','bench','gauge','trace','handle','rose','neck','profile','regard','lift','finish','anchor')
        for f in numbers(frames):
            assert 1<=f<=END
            path=folder/group/f'{f:04}.png'
            path.parent.mkdir(exist_ok=True)
            record=path.with_suffix('.json')
            if record.exists():
                row=read(record)
                assert row['sha256']==sha(path) and row['level']==level and row['settings']==shot.config
                continue
            begin=time.monotonic()
            print('BEGIN_FRAME',group,f,flush=True)
            exposure.mute=False
            sc.animation_data.action.update_tag()
            if START<=f<=OVERHEAD and camera is None:camera=rail(shot,folder)
            k=f+87 if f>OVERHEAD else f
            row=shot.put(k,group)
            if START<=f<=OVERHEAD:
                row['room']=shot.study.update(shot.office,source(f))
                sc.camera=camera
                exposure.mute=True
                sc.animation_data.action.update_tag()
                sc.view_settings.exposure=camera_sample(projection,f)[-1]
                shot.office.update()
                row['camera']=camera_trace.sample(sc,f,OVERHEAD,0)
                row['lights']={o.name:o.data.energy for o in shot.office.objects if o.type=='LIGHT' and not o.hide_render}
            if group in ('cuff','scribe','bench','gauge','trace','handle','rose','neck'):
                row.update(macro=cuff_view(shot,k,group),camera=camera_trace.sample(sc,k,636,0))
            if group in ('profile','regard','lift','finish','anchor'):
                from motion10View import lens
                row.update(macro=lens(shot,k,group),camera=camera_trace.sample(sc,k,636,0))
            if shot.details:
                row.update(macro=still04.lens(shot,k,group),samples=sc.cycles.samples,min_samples=sc.cycles.adaptive_min_samples)
            if level>=7:
                from leadmark import current
                row['graphite']=current(shot,k)
            rd,cy=sc.render,sc.cycles
            assert rd.use_motion_blur and rd.motion_blur_shutter==.5 and rd.motion_blur_position=='CENTER'
            assert cy.device=='GPU' and cy.denoising_use_gpu and cy.denoiser=='OPENIMAGEDENOISE'
            if level>=7 and group=='frames' and f<=248:
                sys.path.insert(0,str(HERE.parent/'master'))
                try:
                    from occupied import export
                    export(shot,row,path,f)
                finally:
                    sys.path.pop(0)
            rd.filepath=str(path)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            row.update(output_frame=f,recipe=sha(manifest),assembly_clock=source(f),level=level,sha256=sha(path),seconds=time.monotonic()-begin)
            dump(record,row)
            print('SHOT',group,f,round(row['seconds'],3),flush=True)

if __name__=='__main__':
    i=sys.argv.index('--')
    folder=Path(sys.argv[i+1])
    if sys.argv[i+2]=="7":
        from ready07 import await_input
        await_input()
        if folder.name!='gesture05R':
            from ready09 import await_input as verify_input
            verify_input()
            if folder.name not in ('gesture06','gesture06R'):
                from motion10Ready import await_input as verify_drawing
                verify_drawing()
                if folder.name not in ('gesture07','gesture07R'):
                    from motion11Ready import await_input as verify_body
                    verify_body()
                    if folder.name not in ('gesture08','gesture08R'):
                        from motion12Ready import await_input as verify_settle
                        verify_settle()
    shot=fixed04.Fixed(bpy.context.scene,folder)
    if sys.argv[i+2]=='--cycles-device':audit(shot,folder)
    else:
        if folder.name=='night01':
            first=folder.parent/'walnut02'
            first.mkdir(exist_ok=True)
            shoot(shot,first,5,'frames:120,230,325')
        spec=sys.argv[i+3]
        if folder.name=='night07':
            for take,sel in [('compasscontrol','rose:120'),('walnut09','frames:120,230,325;rose:120;neck:120;lamp:120')]:
                check=folder.parent/take
                check.mkdir(exist_ok=True)
                if take=='walnut09':
                    from compass04 import compass
                    compass(shot)
                    # 再配置後の対照に対して方位磁針だけを交換し、配置測定を繰り返す。
                    shot.fasten=False
                    from fitdesk import place
                    place(shot,check)
                shoot(shot,check,5,sel)
        if folder.name=='gesture02':
            for take,step,sel in [('handlecontrol',5,'handle:120'),
                ('walnut08',5,'frames:120,230,325;handle:120;lamp:120;trace:290'),
                ('night06',6,'frames:120,230,325;lamp:120;trace:290,307,325;side:325;cuff:325;jaw:120;frames:270,290,307,110,130,190,312,350;cuff:307,350')]:
                check=folder.parent/take
                check.mkdir(exist_ok=True)
                shoot(shot,check,step,sel)
                if take=='handlecontrol':shot.placed=False
            spec+=';frames:110,130,190,312,350;cuff:307,350'
        if folder.name=='gesture01':
            for take,sel in [('standcontrol','gauge:120'),('walnut07','frames:120,230,325;gauge:120;lamp:120')]:
                check=folder.parent/take
                check.mkdir(exist_ok=True)
                shoot(shot,check,5,sel)
            first=folder.parent/'night05'
            first.mkdir(exist_ok=True)
            shoot(shot,first,6,spec+';lamp:120')
            spec+=';frames:367,368,423,424,549'
        if folder.name=='night04':
            for take,sel in [('rulercontrol','bench:120'),('walnut06','frames:120,230,325;bench:120;lamp:120')]:
                first=folder.parent/take
                first.mkdir(exist_ok=True)
                shoot(shot,first,5,sel)
            spec+=';scribe:270,290,307;lamp:120'
        if folder.name=='night03':
            first=folder.parent/'walnut05'
            first.mkdir(exist_ok=True)
            shoot(shot,first,5,'frames:120,230,325')
        if folder.name=='night02':
            for take,selection in [('walnut03','frames:120'),('walnut04','frames:120,230,325')]:
                first=folder.parent/take
                first.mkdir(exist_ok=True)
                shoot(shot,first,5,selection)
            spec+=';cuff:270,325'
        shoot(shot,folder,int(sys.argv[i+2]),spec)
