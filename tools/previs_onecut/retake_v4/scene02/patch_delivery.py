"""補正後のハンドル、C1と撮影の最終照合。"""
from patch_movie import *
import delivery,patch_curve


def package():
    qa=TAKE/'qa'
    patch_curve.inspect()
    delivery.package(TAKE)
    data=read(TAKE/'handoff.json')
    proof=read(qa/'handles.json')
    ref=read(qa/'tangent_limit.json')
    ref['note']='解析曲線の中央差分の刻み検査。linear_interval_before/afterは1/8fのキーを結ぶ割線。本番02の真の左右微分はhandles.jsonのpostに保存。'
    save(qa/'tangent_limit.json',ref)
    for k in ['qa/tangent_limit.json','qa/handles.json','qa/slope.json']:
        p=TAKE/k
        data['inputs'][str(p.relative_to(HOME))]=digest(p)
    data.update(transition_checked=False,curve='qa/handles.json',handle_sha256=proof['sha256'],
        handles={k:proof[k] for k in ['post','frame','step','fps','sha256','module_sha','analytic_error','goal_per_second']},
        actual=proof['post']['rates']['left'],actual_one_sided=proof['post']['rates'],actual_delta=proof['post']['delta'],
        centered={k:data['terminal'][k] for k in data['analytic']},
        tangent_notes='本番02の実微分はactualとactual_one_sided。terminalとsamplesの速度は等間隔1/8f中央差分。one_sidedは片側2次差分、keyed_intervalsは1/8f割線。analyticは連続レールの設計接線。どの差分も実ハンドルの微分を置換しない。',
        restore='shot_path.make(sc)の後にcamera_c1.restore(sc.camera, handoff["handles"], 756)。時刻を−756f移した同じ入力の検査ではnew_center=0。前後5キー値と周囲の直線区間を保持する。',
        continuity_source='本番01の演者・照明・草・毛・土煙・槍・接地を継承。非カメラのキー不変。終端と前後の投影行列はqa/handles.jsonのevaluated参照。')
    data['terminal']['actual_derivative']=data['actual']
    for row in data['samples']:
        if row['frame']==756:row['actual_derivative']=data['actual']
    save(TAKE/'handoff.json',data)
    proof_images=[]
    for f in (754,755,756):
        ref=captured(BASE,f,False)
        target=image(TAKE/('frames'if f==756 else'spot'),f)
        err=Image.fromarray(np.clip(abs(np.array(target,float)-np.array(ref,float))*12,0,255).astype('uint8'))
        proof_images.extend([(f'final01   F{f}',ref),(f'final02 {"control"if f<756 else "frame"}   F{f}',target),(f'abs RGB x12   F{f}',err)])
    montage(qa/'controls.png','左から本番01、再撮影、差分12倍。F754・755の再撮影は対照用。F756だけ本番を差し替え。',proof_images,620,349,3)


def verify():
    qa=TAKE/'qa'
    movie=read(TAKE/'movie.json')
    state=read(TAKE/'handoff.json')
    capture=read(qa/'capture.json')
    decoded=read(qa/'decoded.json')
    settings=read(TAKE/'settings.json')
    old=read(BASE/'qa/decoded.json')
    original=read(BASE/'qa/capture.json')
    assert movie['size']==state['size']==[1280,720] and movie['count']==movie['unique']==len(decoded)==END
    assert movie['duration_s']==25.2 and movie['pts_contiguous'] and movie['fps']==30
    assert digest(TAKE/movie['mp4'])==movie['sha256']==state['mp4_sha256']
    assert digest(TAKE/'frames/0756.png')==state['end_png_sha256']==movie['end_sha256']
    assert digest(TAKE/'decoded/0755.png')==state['decoded_end_sha256']
    assert decoded[-1]['rgb_sha256']==state['decoded_end_rgb_sha256']
    assert digest(qa/'decoded.json')==movie['decode_sha256']==state['decode_sha256']
    assert digest(qa/'capture.json')==movie['capture_sha256']==state['capture_sha256']
    for k in ('camera','settings'):
        assert digest(TAKE/(k+'.json'))==capture[k]==state[k+'_sha256']
    assert capture['log']==digest(TAKE/'cycles.log')
    assert state['source_sha256']==digest(MOTION/'stage.blend')
    assert state['actual_one_sided']['left']==state['actual_one_sided']['right']==state['actual']
    assert state['terminal']==next(r for r in state['samples']if r['relative_frame']==0)
    assert not state['staff']['B']['held'] and state['global_last_index']==1115
    for k,h in {**state['trajectory'],**state['inputs'],**read(qa/'phase_files.json')}.items():assert digest(HOME/k)==h,k
    assert (qa/'timed.framemd5').read_text()==(qa/'decode.framemd5').read_text()
    assert read(qa/'timed.json')['unique']==756
    assert read(qa/'edge_movie.json')['frames']==30 and read(qa/'edge_movie.json')['sha256']==digest(qa/'edge.mp4')
    assert read(qa/'edge_calibration.json')['source']==str(S1.relative_to(HOME))
    for k,r in read(qa/'playback.json')['videos'].items():
        assert digest(qa/(k+'.mp4'))==r['sha256'] and r['frames']==r['unique']
    light=read(qa/'light_motion.json')['checks']
    source=read(qa/'light_source_1_756.json')['samples']
    stream=read(qa/'light_decoded_1_756.json')['samples']
    poses={r['frame']:r for r in read(TAKE/'camera.json')['rows']}
    assert len(source)==len(stream)==len(light)==len(capture['frames'])==756
    changes=[]
    for f,(m,d,l,a,b)in enumerate(zip(capture['frames'],decoded,light,source,stream),1):
        assert m['frame']==d['frame']==l['f']==a['f']==b['f']==f and d['decoded']==f-1
        assert abs(d['mean']-b['mean'])<.0003 and abs(d['src_mean']-a['mean'])<.0003
        assert l['matrix']==l['energy_rgb']==0
        assert m['sha256']==digest(TAKE/f'frames/{f:04}.png')
        assert m['metadata_sha256']==digest(TAKE/f'frames/{f:04}.json')
        assert (m['sha256']==original['frames'][f-1]['sha256'])==(f<756)
        assert m['samples']==32 and m['oidn_gpu'] and not m['light_tree'] and not m['persistent']
        for k,v in m['camera'].items():assert poses[f][k]==v
        actual=captured(TAKE,f)
        assert hashlib.sha256(actual.tobytes()).hexdigest()==d['rgb_sha256']
        if d['rgb_sha256']!=old[f-1]['rgb_sha256']:
            delta=abs(luma(actual)-luma(captured(BASE,f)))
            changes.append(dict(f=f,mae=delta.mean(),maximum=delta.max()))
    save(qa/'recode.json',dict(raw=[756],changed_decoded=changes,old_sha=digest(BASE/'movie.json')))
    scripts={HOME/k for k in settings['scripts']}
    scripts.update(HERE/k for k in ['final02.sh','patch_movie.py','patch_curve.py','patch_quality.py','patch_delivery.py',
        'final_movie.py','final_quality.py','rail_limit.py','delivery.py','continuity.py','replay.py','comparison.py',
        'evidence.py','light_motion.py','illumination.py','linear.py','phase_screen.py','prologue.py','preview_checks.py',
        'rushes.py','score.py','sheets.py','lab.py','verify_preview.py','load_check.py','clearance.py','tunnel.py',
        'light_report.py','pickup.py'])
    scripts.update([HERE.parent/'movie.py',HERE.parent/'capture.py'])
    files=[TAKE/k for k in ['handoff.json','settings.json','camera.json','cycles.log','actors.log','continuity.log','movie.json',movie['mp4'],'registration.log','test.json']]
    files.extend([BASE/'qa/validation.json',BASE/'qa/capture.json',BASE/'qa/decoded.json',BASE/'settings.json',BASE/'handoff.json'])
    files.extend(TAKE.glob('spot/*'))
    files.extend(p for p in qa.rglob('*') if p.is_file() and p.name!='validation.json')
    files.extend(HOME/v['file']for v in capture['logs'].values())
    for p in scripts:
        saved=TAKE/'sources'/p.relative_to(HOME)
        saved.parent.mkdir(exist_ok=True,parents=True)
        copy_checked(p,saved,digest(p))
        files.extend([p,saved])
    index={str(p.relative_to(HOME)):digest(p)for p in sorted(files)}
    save(qa/'validation.json',dict(hashes=index,settings=digest(TAKE/'settings.json'),movie=movie,static=settings['approval'],
        preview=settings['preview'],parent=settings['parent_approval'],handoff=digest(TAKE/'handoff.json'),frames=END,
        device='M5 Pro Metal / GPU OpenImageDenoise',tripod=[77,0],timing=read(qa/'devices.json')['times'],
        contact=state['spear'],handles=state['handle_sha256'],actual_delta=state['actual_delta'],checked_next_scene=False))
    print('VERIFIED',len(index),digest(qa/'validation.json'),digest(TAKE/'handoff.json'),len(changes),flush=True)


if __name__=='__main__':
    package()
    verify()
