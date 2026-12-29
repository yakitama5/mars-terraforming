"""F542の診断専用。採用原板・カメラ・撮影ゲートはそのまま保つ。"""
from pathlib import Path
import sys
import json
import os
import subprocess
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'assets/v5_retake_assets/scene02'
STAGE=ROOT/'assets/v4_retake_assets/scene02/motion01/stage.blend'


def launch(name):
    assert Path(os.environ['MARS_SERIAL_LOCK'])==OUT.parent/'cycles.lock' and name.isidentifier()
    folder=OUT/name
    folder.mkdir(exist_ok=True)
    cmd=['/Applications/Blender.app/Contents/MacOS/Blender','--factory-startup','--disable-autoexec',
         '-b',STAGE,'--debug-cycles','--python-exit-code','1','-P',Path(__file__),'--',
         folder,'--cycles-device','METAL']
    with (folder/'control.log').open('a') as log:
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as proc:
            flags=set()
            for line in proc.stdout:
                log.write(line)
                for label in ('Path tracing on:', 'Denoising on:'):
                    if label in line:
                        assert '(Metal)' in line and 'Apple M5 Pro' in line
                        flags.add(label)
                if line.startswith(('PAD ','BEGIN_FRAME ','SHOT ')):
                    log.flush()
                    print(line.strip(),flush=True)
                if line.startswith('SHOT '):
                    assert len(flags)==2
                    flags.clear()
            if proc.wait():raise RuntimeError(log.name)


def inspect(folder):
    sys.path.insert(0,str(HERE))
    import capture as c
    import bpy
    import numpy as np
    from mathutils import Vector
    import footing
    sc=bpy.context.scene
    gate=OUT/'gate04'
    cfg=c.read(gate/'settings.json')
    for key,h in cfg['scripts'].items():assert c.digest(HERE/key)==h
    c.metal(sc)
    rd,cy=sc.render,sc.cycles
    rd.fps,rd.fps_base=30,1
    rd.resolution_percentage=100
    rd.resolution_x,rd.resolution_y=1280,720
    rd.pixel_aspect_x,rd.pixel_aspect_y=1,1
    rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position=True,.5,'CENTER'
    rd.image_settings.file_format='PNG'
    rd.image_settings.color_mode,rd.image_settings.color_depth='RGB','8'
    rd.image_settings.compression=15
    sc.view_settings.view_transform='AgX'
    c.shot_path.PathCurve=c.lens.Lens
    c.shot_path.make(sc)
    c.shot_path.rims(sc)
    c.relight.configure(sc,'chosen')
    handoff=c.read(c.V4/'handoff.json')
    c.camera_c1.restore(sc.camera,handoff['handles'],756)
    field=c.fields.Fields(sc)
    grain=c.look.optics(sc)
    c.lens.seed(sc)
    qa,saved=footing.prepare(sc,field)
    assert qa==c.read(gate/'foot.json')
    cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold=32,8,.031
    graph=bpy.context.evaluated_depsgraph_get()
    rows=[]
    keys=[sc.objects[f'Steppe {k}'].data.shape_keys.key_blocks[footing.PRESS] for k in range(4)]
    controls=[]
    for ob,base,pts,attrs in field.layers:
        if 'hoof_contact' not in attrs or not any(a is attrs['hoof_contact'][2] for a,_ in saved):continue
        group=next(m.node_group for m in ob.modifiers if m.type=='NODES')
        node=next(n for n in group.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute'
                  and n.inputs['Name'].default_value=='hoof_contact')
        pressure=node.outputs['Attribute'].links[0].to_node.outputs[1].links[0].to_node
        controls.append((ob,pressure))
    assert len(controls)==5
    for n in range(526,543):
        for tick in (-2,-1,0,1,2):
            f=n+tick/8
            sc.frame_set(int(f),subframe=f%1)
            p=[k.value for k in keys]
            g=[node.inputs[1].default_value for ob,node in controls]
            if f<=541:assert max(p+g)==0
            rows.append(dict(frame=f,keys=p,nodes=g))
    c.write(folder/'exposure.json',rows)
    # 同じ設定の診断用実行中に樹冠と投げ手の見切れも再計測する。
    import geometry04
    import trajectory
    terminal=c.camera_trace.sample(sc,756,756,360)
    c.write(folder/'trajectory.json',trajectory.inspect(sc,handoff,terminal))
    c.write(folder/'foot.json',qa)
    sc.frame_set(542)
    flags=[(o,o.hide_viewport) for o in sc.objects]
    geometry04.inspect(sc,folder)
    sc.frame_set(542)
    for item,flag in flags:
        if item.hide_viewport!=flag:item.hide_viewport=flag
    field.update(sc,542)
    reference=c.camera_trace.sample(sc,542,756,360)
    assert reference==c.read(gate/'frames/0542.json')['camera']
    c.hunt.cull(sc,542)
    grain(902)
    # 比較する両画は風、旧の複製株の時計、土煙などをすべて同じまま残す。
    active=[]
    for ob,node in controls:
        attr=ob.data.attributes['hoof_contact']
        values=np.empty((len(attr.data),3),'f')
        attr.data.foreach_get('vector',values.ravel())
        active.append((ob,values))
    def shoot(label,press):
        for key in keys:key.mute=not press
        for ob,data in active:
            a=data.copy()
            if not press:a[:,1]=0
            ob.data.attributes['hoof_contact'].data.foreach_set('vector',a.ravel())
            ob.data.update()
        bpy.context.view_layer.update()
        path=folder/(label+'.png')
        assert not path.exists()
        start=time.monotonic()
        print('BEGIN_FRAME',label,flush=True)
        rd.filepath=str(path)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        row=dict(frame=542,label=label,pressure=press,seconds=time.monotonic()-start,
                 sha256=c.digest(path),pose=c.camera_trace.sample(sc,542,756,360) if label.startswith('front') else [list(v) for v in sc.camera.matrix_world])
        c.write(path.with_suffix('.json'),row)
        print('SHOT',label,row['seconds'],flush=True)
    shoot('front_free',False)
    # 同一条件の再撮を差の基準にする。色・デノイズ等による残差を把握する。
    shoot('front_press',True)
    hidden=[sc.objects[footing.FUR],sc.objects[footing.FUR].parent,
            sc.objects['Wool undercoat'],sc.objects['Ankle wool']]
    for ob in hidden:
        ob.hide_render=True
        ob.visible_camera=False
    center=Vector(qa['sole']['center'])
    data=bpy.data.cameras.new('Sole audit')
    data.type='ORTHO'
    data.ortho_scale=2.10
    cam=bpy.data.objects.new(data.name,data)
    sc.collection.objects.link(cam)
    cam.location=center+Vector((0,0,3.2))
    sc.camera=cam
    c.write(folder/'control.json',dict(center=list(center),width=data.ortho_scale,
            hidden=[o.name for o in hidden],script=c.digest(Path(__file__)),gate=c.digest(gate/'settings.json')))
    shoot('top_free',False)
    shoot('top_press',True)
    # 原板の掌の基準骨を槍の局所座標に戻し、加速した時刻でのずれを測る。
    for ob in sc.objects:
        if ob.type in ('MESH','VOLUME'):ob.hide_viewport=True
    arm=sc.objects['Armature.002']
    staff=sc.objects['Staff 2']
    seq=[]
    ref=None
    for tick in range(574*8,692*8+1):
        n=tick/8
        f=c.source(n)
        sc.frame_set(int(f),subframe=f%1)
        h=arm.matrix_world@arm.pose.bones['R_Hand'].matrix
        local=staff.matrix_world.inverted()@h
        if ref is None:ref=local.copy()
        delta=(staff.matrix_world@ref).translation-h.translation
        rotation=local.to_quaternion().rotation_difference(ref.to_quaternion())
        angle=min(rotation.angle,6.283185307179586-rotation.angle)
        seq.append(dict(frame=n,old=f,local=list(local.translation),slip_mm=1000*delta.length,
                        degrees=abs(angle*180/3.141592653589793)))
    c.write(folder/'grip.json',dict(rows=seq,peak_pre_mm=max(r['slip_mm'] for r in seq if r['frame']<=688),
            peak_pre_deg=max(r['degrees']for r in seq if r['frame']<=688)))


if __name__=='__main__':
    if '--' in sys.argv:inspect(Path(sys.argv[sys.argv.index('--')+1]))
    else:launch(sys.argv[1])
