"""試写中の解像度混在と、試写から本番への露光・カメラ・時刻の変化を検出する。"""
from readout import *
from continuity import CAMERA_FIELDS,diff


def entry(r):
    """縮小コピーでなく撮影時のJSONを確認。新たに露光した区間にだけ適用。"""
    p=BASE/r['capture']
    assert sha(p)==r['input_hash'],p
    frame=read(p.with_suffix('.json'))
    assert frame['frame']==r['frame'] and frame['sha256']==r['input_hash']
    assert frame['camera']['shutter_frames']==.5 and frame['camera']['shutter_position']=='CENTER'
    return frame


def stills(wd,scene,first,last):
    cells=[]
    for f in range(first,last+1):
        g=global_frame(scene,f)
        frame=picture(wd/f'plates/{g:04}.png')
        y=film.luminance(frame.astype('f'))
        if cells:change=average_abs(y,prev)
        else:change=None
        cells.append(dict(G=g,frame=f,mean=float(y.mean()),fine=float(cv2.Laplacian(y,-1).std()),
                          delta=change))
        prev=y
    return cells


def fixed_camera(rows):
    """採用原画の撮影票で再検査。煙を透過した光と、地上の実カメラを混同しない。"""
    root=VAULT/'scene06'/f'native{S6}'
    hit=read(root/'contact.json')
    last=hit['first_frame']
    assert last==round(hit['first_contact']) and hit['end']==last+.25
    series=[]
    for f in range(1,last+4):
        row=rows[global_frame(6,f)-1]
        src=entry(row)
        cam=src['camera']
        if f==1:prior=cam
        values=diff(cam,prior,CAMERA_FIELDS)
        motion=float(np.linalg.norm(np.subtract(cam['position_m'],prior['position_m']))*1000.)
        series.append(dict(F=f,G=row['G'],source=row['capture'],delta=values,mm=motion,
                           press=src['body']['press']))
        if f<=last:assert not any(values.values()) and motion==0 and not src['body']['press']
    assert all(s['mm']>0 and s['press']>0 for s in series[last:])
    return dict(contact=hit['first_contact'],F=last,end=hit['end'],hash=sha(root/'contact.json'),
                held=last,max_mm=max(x['mm']for x in series[:last]),frames=series)


def check(stage,index):
    before(stage)
    assert stage in ('B','C')
    wd=book(stage,index)
    rows=read(wd/'order.json')
    fix=VAULT/'scene02'/PROXY[2]/'preview_fix.json'
    lens=read(fix)
    assert lens['scripts']=={'preview.py':sha(SRC/'scene02/preview.py')}
    assert lens['gate_settings']==sha(VAULT/'scene02'/S2/'settings.json')
    assert lens['trajectory']==sha(VAULT/'scene02'/S2/'trajectory.json')
    assert lens['raw']['rates']['left']==lens['raw']['rates']['right']
    assert lens['normalized']['rates']==lens['reference']['rates']
    assert not any(lens['raw']['delta'].values())
    assert not any(lens['normalized']['delta'].values())
    earlier=None
    if stage=='C':
        approved=book('B',pass_record('B').stem[1:])
        register=read(approved/'submission.json')
        assert register['files']['order.json']==sha(approved/'order.json')
        earlier=read(approved/'order.json')
        assert len(earlier)==len(rows)
    report={}
    for s in (2,4,6):
        shots=[r for r in rows if s==r['scene'] and r['shoot'] and not special(s,r['frame'])]
        assert len(shots)=={2:335,4:56,6:360}[s]
        assert shots[-1]['frame']-shots[0]['frame']+1==len(shots)
        changes=[]
        for r in shots:
            now=entry(r)
            if stage=='B':
                expected=field_take(r['frame'],True)if s==2 else PROXY[s]
                assert Path(r['capture']).parents[1].name==expected
                assert r['input']==r['capture']
                assert picture(BASE/r['input']).shape[:2]==(480,854)
            else:
                older=earlier[r['k']]
                assert all(older[k]==r[k] for k in ['G','frame','old_frame','old_G','emulsion','scene','shoot'])
                prev=entry(older)
                delta=diff(now['camera'],prev['camera'],CAMERA_FIELDS)
                changes.append(dict(G=r['G'],delta=delta))
        maxima={k:max(c['delta'][k] for c in changes) for k in CAMERA_FIELDS} if changes else {}
        report[s]=dict(first=shots[0]['G'],last=shots[-1]['G'],count=len(shots),maximum=maxima,cameras=changes)
        if changes:
            # 実寸センサー縦・縦画角は854×480の画素比の丸めを許容。他の撮影値は同一。
            assert max(maxima.values())<1.e-5,(s,maxima)
            assert max(maxima[k] for k in ('camera_world','lens_mm','exposure_ev','fstop','focus_m'))==0,(s,maxima)
    examples={}
    for s,a,b,label in [(4,390,418,'設計図の細線'),(6,23,43,'月面の細かな砂')]:
        seq=stills(wd,s,a,b)
        examples[s]=seq
        charts=[('高周波成分',{'輝度ラプラシアンの標準偏差':[z['fine'] for z in seq[1:]]}),
                ('コマ間の変化',{'輝度の平均絶対差':[z['delta'] for z in seq[1:]]})]
        curves(wd/f'sampling/s{s:02}.png',label+'    試写の解像度と画の安定性'if stage=='B'else label+'    本番の解像度と画の安定性',
               [z['frame']for z in seq[1:]],charts,range(a+1,b+1,3),'結合に用いた原画。月面の値は本番と同じ強さの粒状処理後。')
    path=VAULT/'scene02'/crosswind.TAKES[stage=='B']
    trace=read(path/'wind.json')
    assert trace['script']==sha(SRC/'scene02/crosswind.py')==sha(path/'crosswind.py')
    assert trace['source']==sha(crosswind.BLEND)
    assert trace['first']==crosswind.START and trace['last']==crosswind.END
    assert all(not x['after']['upper'] for x in trace['samples'])
    assert len(trace['samples'])==(crosswind.END-crosswind.START+3)*3
    assert any(x['before']['upper']for x in trace['samples'])
    for name in ['foot.json','mapping.json','trajectory.json','settings.json']:
        assert sha(path/name)==sha(VAULT/'scene02'/(PROXY[2]if stage=='B'else FULL2)/name)
    if stage=='C':save(wd/'sampling/fixed-camera.json',fixed_camera(rows))
    save(wd/'sampling.json',dict(source=sha(wd/'order.json'),checks=report,examples=examples,
        crosswind=dict(receipt=sha(path/'wind.json'),trace=trace),
        sensor=dict(receipt=sha(fix),source=str(fix.relative_to(BASE)),**lens),
        prior=sha(approved/'order.json')if stage=='C'else None,script=sha(Path(__file__))))
    print('解像度とカメラ',stage,{s:v['count']for s,v in report.items()},flush=True)


if __name__=='__main__':check(*sys.argv[1:])
