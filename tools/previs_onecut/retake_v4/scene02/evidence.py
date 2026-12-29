"""原画の来歴、焦点・投影、接地、放出と比較画像を一つの審査目録から照合する。"""
from score import *
from sheets import cut,image,montage,OLD,S1



def palm(take):
    qa=take/'qa'
    record=read(take/'palm.json')
    after=OUT/'wrist06'
    before=OUT/'wrist_before'
    macro=after/'angle1/0722.json'
    original_camera=OUT/'wrist_final/angle1/0722.json'
    if original_camera.exists():assert read(macro)['camera']==read(original_camera)['camera']
    samples=record['rays']
    assert record['non_manifold']==record['open']==0
    assert all(r['hit_count']==r['samples']==81 and min(h[4]for h in r['hits'])>0 for r in samples)
    view=image(after/'angle1',722)
    frame=view.crop((480,100,765,385)).resize((855,855))
    draw=ImageDraw.Draw(frame)
    for i,r in enumerate(samples):
        x,y=r['pixel']
        x=(x-480)*3;y=(y-100)*3
        draw.rectangle((x-13,y-13,x+13,y+13),outline='#32f8c0',width=2)
        shift=-160 if i in [0,3] else 160
        row=y+(30 if i in [2,3] else -15)
        draw.line((x,y,x+shift,row),fill=WHITE,width=1)
        draw.text((x+shift-18,row-9),f'R{i+1}',font=FONT,fill=WHITE,stroke_width=2,stroke_fill=BG)
    canvas=Image.new('RGB',(1550,954),BG)
    canvas.paste(frame,(15,70))
    d=ImageDraw.Draw(canvas)
    d.text((16,16),'F722　手首を追う接写 ／ 暗部の面連結とカメラからの交差検査',font=JP,fill=WHITE)
    d.text((902,110),'9 × 9 本ずつのレイを掌・前腕の三角形に照射',font=JP,fill=WHITE)
    for i,r in enumerate(samples):
        distances=[h[3] for h in r['hits']]
        d.text((902,168+54*i),f"R{i+1}   {str(r['pixel']):<13} {r['hit_count']}/81    {min(distances):.3f} - {max(distances):.3f} m",font=FONT,fill=WHITE)
    for i,text in enumerate([f"計 {record['edges']:,} 辺、開放縁 {record['open']}、方向・接続異常 {record['non_manifold']}",
        '検査領域は手の原点から23cm以内の右手・前腕。',
        '指の付け根の暗部は全て手の表側に当たる。',
        '皮膚の折り目と陰影は接写で見える。',
        '下段は本カメラの同時刻、原画の等倍切り出し。']):
        d.text((902,480+37*i),text,font=JP,fill=WHITE)
    pose=read(take/'camera.json')['rows']
    row=next(r for r in pose if r['frame']==722)
    canvas.paste(cut(image(take/'keys',722),row['B']['px']['R_Hand'],600,238),(908,681))
    canvas.save(qa/'palm_722.png')
    group=[]
    for view in ['angle1','angle2']:
        for tag,folder in [('initial',before),('corrected',after)]:
            if not (folder/view/'0694.png').exists(): continue
            group.append((f"{tag}    {view}    F694",image(folder/view,694)))
    label='右掌と前腕の接合 ／ 左が初期の破綻。右が修復後。接写は画角調整あり。' if len(group)==4 else '修復後の右掌と前腕、2方向の接写。'
    montage(qa/'seam_694.png',label,group,816,459,2)
    for i,seq in enumerate([(716,717,718,719),(720,721,722,723,724)]):
        group=[(f"F{f}   {view}",image(after/view,f))for f in seq for view in ('angle1','angle2')]
        montage(qa/f'close_{i+1}.png','掌の追従検査、別角度2視点 ／ 本編と同じ露光、背景・被写界深度・粒子なし。',group,736,414,2)


def match_cut(qa,a,b):
    stats=[]
    panels=[]
    incoming='S2 F0' if qa.name=='shared' else 'S2 F1'
    for label,im in [('S1 F360',a),(incoming,b)]:
        y=im@np.array([.2126,.7152,.0722])
        patch=im[235:359,328:938]
        title=(patch[...,2]>140)&(patch[...,0]>186)&(patch[...,1]>170)&(abs(patch[...,0]-patch[...,2])<60)
        rows,cols=np.where(title)
        arc=[]
        for i,r in enumerate(im[34:599]):
            idx=np.flatnonzero((r[:,0]>66)&(r[:,0]>r[:,2]+15))
            idx=idx[(idx>651)&(idx<992)]
            if len(idx):arc.append([idx.max(),i+34])
        v=np.array(arc)
        z=np.linalg.lstsq(np.c_[2*v,np.ones(len(v))],(v*v).sum(axis=1),rcond=None)[0]
        radius=np.sqrt(z[2]+z[:2]@z[:2])
        area=np.r_[y[:,:248],y[:,-248:]]
        stats.append(dict(source=label,center=z[:2].tolist(),diameter_px=radius*2,
             arc_points=len(arc),arc_rms_px=np.sqrt(np.mean((norm(v-z[:2])-radius)**2)),
             title_xyxy=[int(cols.min()+328),int(rows.min()+235),int(cols.max()+328),int(rows.max()+235)],
             title_count=len(rows),title_mean=y[235:359,328:938][title].mean(),
             star_wings_mean=area.mean(),star_wings_std=area.std(),
             terminator_row_392=y[390:395,320:965].mean(0).tolist()))
        panels.append((label,Image.fromarray(im.astype('uint8'))))
    delta=abs(a-b)
    panels.extend([('abs RGB x6',Image.fromarray(np.clip(delta*6,0,255).astype('uint8'))),
                   ('abs RGB x1',Image.fromarray(delta.astype('uint8')))])
    montage(qa/'match.png','境界の原画と絶対差分 ／ 上段は前カットの本番末尾と今回の原画。下段左は差分を6倍表示。',panels,880,495,2)
    save(qa/'match.json',dict(srgb255=True,description='照明側の赤い円弧を横走査して円を最小二乗で近似。題字は明色かつ低彩度のマスク。空は両端248px、明暗境界はy392の5行平均。',rows=stats,
       delta_luma=np.mean(abs((a-b)@np.array([.2126,.7152,.0722]))),
       center_displacement=norm(np.subtract(stats[0]['center'],stats[1]['center'])),
       diameter_change=stats[1]['diameter_px']-stats[0]['diameter_px']))


def audit(take):
    qa=take/'qa'
    settings=read(take/'settings.json')
    for name,sha in settings['scripts'].items():assert digest(HOME/name)==sha,name
    source=MOTION/'stage.blend'
    assert digest(source)==settings['source']
    assert settings['fps']==30 and settings['shutter']==.5 and settings['position']=='CENTER'
    assert settings['size']==[1280,720] and settings['blender']=='5.3.1'
    assert settings['color']=='AgX' and settings['denoiser']=='OPENIMAGEDENOISE'
    assert settings['donor']==digest(REF/'african-elephant-bull-rigged-animated.glb')
    assert settings['motion']==digest(REF/'run.npz') and settings['entry']==digest(S1/'handoff.json')
    assert settings['original']==digest(OLD.parents[1]/'scene02/colab_bundle/scene02.blend')
    for name,meta in read(REF/'sources.json')['files'].items():assert digest(REF/name)==meta['sha256']
    records=read(STUDY/'observations.json')['rows']
    assert [(r['movie'],r['k']) for r in records]==[(i,k) for i,n in [(1,93),(2,266)] for k in range(n)]
    assert take.name=='still06' and not settings['light_tree'] and not settings['persistent']
    logs=capture(take)
    frames=logs['frames']
    wanted=set(KEYS+list(range(1,16))+list(range(705,736)))
    assert wanted.issubset({r['frame']for r in frames})
    assert len(frames)==188 and all(r['group']=='keys' for r in frames)
    assert {p.stem for p in (take/'keys').glob('*.png')}=={f"{r['frame']:04}"for r in frames}
    assert len(set(r['sha256']for r in frames))==len(frames)
    poses=read(take/'camera.json')
    cameras={r['frame']:r for r in poses['rows']}
    for item in frames:
        f=item['frame']
        row=read(take/f'keys/{f:04}.json')
        assert row['camera']['view_transform']=='AgX'
        assert (row['samples'],row['min_samples'],row['threshold'])==(32,8,float(np.float32(.031)))
        with Image.open(take/f'keys/{f:04}.png') as pic:
            assert pic.size==(1280,720) and pic.mode=='RGB'
            pic.load()
        assert row['camera']['shutter_frames']==.5
        assert row['camera']['fps']==30 and row['camera']['shutter_position']=='CENTER'
        assert row['camera']['camera_world']==cameras[f]['camera_world'],f
        assert row['camera']['projection']==cameras[f]['projection'],f
        assert row['camera']['focus_m']==cameras[f]['focus_m'],f
    assert poses['tripod_samples']==77 and poses['tripod_max_change']==0
    logs['duration_mean_s']=np.mean([r['seconds']for r in frames])
    save(qa/'capture.json',logs)
    close=capture(OUT/'wrist06')
    assert len(close['frames'])==20
    save(qa/'close_capture.json',close)
    checks=read(qa/'motion.json')
    assert max(checks['intersections'].values())==0
    assert min(q['minimum']for q in checks['near'].values())>0
    for h in checks['contacts'].values():
        assert h['shaft_hits']==h['body_hits']==h['shaft_pairs']==0
        assert h['min_contact_count']>0 and h['max_wrist_mm']<.1
    assert checks['cast']['max_ballistic_error_mm']<.05
    assert checks['ballistic']['ground_f']>756.25
    report=read(MOTION/'load.json')
    assert report['sole_points']==8807 and report['support_min']>=1 and not report['inverted']
    assert max(report['max_slip_mm'])<.044
    a=np.array(image(S1/'frames',360),float)
    b=np.array(image(take/'keys',1),float)
    match_cut(qa,a,b)
    paths=[take/n for n in ('settings.json','camera.json','near.json','hands.json','palm.json','ballistic.json','clearance.json')]
    paths.extend(MOTION/n for n in ('donor.json','target.json','footprints.json','cast.json','load.json','source_pose.npz','dust.json'))
    paths.extend([STUDY/'observations.json',REF/'sources.json',REF/'run.npz',STUDY/'comparison/comparison.json',S1/'handoff.json'])
    paths.extend([MOTION/'profile_ret.npz',STUDY/'profile_donor.npz'])
    paths.extend(sorted((STUDY/'comparison').glob('*.png')))
    paths.extend([STUDY/'comparison/phase.json',STUDY/'comparison/scale.json'])
    paths.extend(sorted((take/'keys').glob('*.json')))
    paths.extend(sorted(p for p in qa.glob('*') if p.suffix in {'.md','.png','.json'} and p.name!='validation.json'))
    if take.name=='still06':
        paths.extend(sorted((qa/'shared').glob('*')))
        paths.extend(OUT/'shared06'/k for k in ('match.json','cycles.log','settings.json'))
        paths.extend(sorted((OUT/'shared06/keys').glob('*')))
        paths.extend(OUT/'still04'/k for k in ('camera.json','cycles.log','settings.json','qa/validation.json','qa/capture.json'))
    paths.extend([take/'lamps.npz',take/'support.json',OUT/'wrist06/cycles.log',OUT/'angles06/cycles.log'])
    paths.extend(sorted((OUT/'angles06').glob('*/*')))
    paths.extend(sorted((OUT/'wrist06').glob('angle*/*')))
    paths.extend(sorted(take.glob('*.log')))
    paths.extend([STUDY/'comparison/still06_phase.json'])
    # 診断ファイルのハッシュだけでなく原画からの対応を再走査する。
    controls=read(OUT/'rebuild/audit.json')
    controls.update(read(qa/'repeat.json')['captures'])
    for name,archive in controls.items():
        root=OUT/'rebuild'/name
        expected=capture(root)
        assert archive['cycles_sha256']==expected['cycles_sha256'],name
        assert len(archive['frames'])==len(expected['frames']),name
        paths.extend([root/'settings.json',root/'cycles.log'])
        for rec,entry in zip(archive['frames'],expected['frames']):
            assert all(rec[k]==v for k,v in entry.items()),(name,entry)
            base=root/rec['group']/f"{entry['frame']:04}.png"
            for ext in ('.before.json','.after.json','.exr','.json'):
                if ext in rec:assert digest(base.with_suffix(ext))==rec[ext],(name,ext)
    paths.extend(sorted((OUT/'rebuild').glob('*.json')))
    paths.extend(sorted((OUT/'rebuild').glob('*/contributions.json')))
    paths.extend(sorted(p for p in HERE.glob('*') if p.suffix in ('.py','.md','.sh') and p.name!='review.json'))
    # 後の撮影段階でスクリプトが更新されても静止ゲートの再現版を残す。
    import shutil
    archive=take/'sources'
    inputs=set(HOME/n for n in settings['scripts'] if n.startswith('retake_v4/'))
    inputs.update(p for p in paths if p.parent==HERE)
    for p in sorted(inputs):
        dest=archive/p.relative_to(HOME)
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists():shutil.copy2(p,dest)
        assert digest(p)==digest(dest),p
        paths.append(dest)
    index={str(p.relative_to(HOME)):digest(p) for p in paths}
    save(qa/'validation.json',dict(files=index,scene1_last_sha256=digest(S1/'frames/0360.png'),
        first_sha256=digest(take/'keys/0001.png'),boundary_mean_abs_rgb=np.mean(abs(a-b)),
        stills=len(frames),mb=.5,gpu='Apple M5 Pro Metal / OpenImageDenoise',motion=checks))
    print('VALIDATED',len(frames),np.mean(abs(a-b)),flush=True)


if __name__=='__main__':
    path=OUT/sys.argv[1]
    palm(path)
    audit(path)
