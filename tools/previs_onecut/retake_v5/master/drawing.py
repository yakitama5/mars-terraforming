"""工房で最後の筆記、俯瞰、ワイヤ、立ち上がりと発射前動作を同じ時計で照合。"""
from clockwork import *
from panels import *


def cover(target,take='native01'):
    home=VAULT/'scene04'/take
    output=target/'04'
    output.mkdir(exist_ok=True,parents=True)
    arc=read(home/'arc.json')
    assert arc['script']==sha(SRC/'scene04/expose.py') and arc['timing']==sha(SRC/'scene04/timing04.py')
    assert max(v for group in arc['delta'].values() for v in group.values())==0
    assert arc['dot_min']>0 and arc['min_m_s']>0
    assert plan.WIRE==plan.OVERHEAD+1==424 and plan.LIFT==433
    assert 'show=n>510' in (BASE/'v3/erection.py').read_text()
    assert 'curve(n,520.,65.)' in (BASE/'v3/projection.py').read_text()
    native=[int(f.stem) for f in sorted((home/'frames').glob('*.png'))]
    checked=[]
    def path(f):
        return home/f'frames/{f:04}.png' if reshoot(4,f) else previous(4,source(4,f))
    def shot(f):
        return picture(path(f))
    def label(f):
        return f'F{f:03}   G{global_frame(4,f):04}    {timecode(global_frame(4,f))}'
    for f in native:
        h=read(path(f).with_suffix('.json'))
        assert h['sha256']==sha(path(f)) and h['v5_arc']==sha(home/'arc.json')
        assert h['frame']==h['actor_clock']==f and h['assembly_clock']==source(4,f)
        assert h['device']=='GPU' and h['oidn_gpu'] and h['denoiser']=='OPENIMAGEDENOISE'
        assert h['camera']['shutter_frames']==.5 and h['camera']['shutter_position']=='CENTER'
        checked.append((f,h['sha256']))
    timeline=[87,176,207,270,294,307,332,357,367,368,377,381,388,396,401,405,410,414,
              418,423,424,429,433,439,448,458,472,485,498,515,533,543,547,549]
    grid(output/'scene.png','04   紙を走る鉛筆から発射台へ',
         [(label(f),shot(f))for f in timeline],5,336,'F は章内、G は通しのコマ番号。末尾は分・秒と30 fpsの端数。')
    compare=[]
    for f in [401,414,423,429,437,448,463,483,498,510]:
        compare.extend([(f'v4   K{f}',picture(previous(4,f))),(f'v5   {label(f)}',shot(f))])
    for i in range(2):
        grid(output/f'before-{i+1}.png','04   同じ演技開始からの経過を比較',
             compare[10*i:10*i+10],2,600,'左は旧版、右は今回。原画のフルフレーム。')
    for i,start in enumerate([414,430]):
        cells=[]
        for f in range(start,start+16):
            a=shot(f)
            deg=read(path(f).with_suffix('.json'))['launch']['degrees']
            cells.append((f'F{f}   {deg:.4f}°',crop(a,(571,0,344,720))))
        grid(output/f'wire-{i+1}.png','04   インク面から骨組みへ   連続16コマ',
             cells,8,229,'角度はモデルの回転量。光る骨組みは起立の9コマ前から紙に沿って成長。')
    grid(output/'wire-native.png','04   骨組みの出現と離床   等倍',
         [(f'F{f}   K{int(source(4,f))}',crop(shot(f),(535,0,355,720))) for f in [423,424,427,429,433,435,440,445]],4,355)
    grid(output/'drawing-native.png','04   筆記と定規から上昇へ   等倍',
         [(label(f),crop(shot(f),(310,65,710,590))) for f in (176,207,294,307,357,368)],2,710)
    transition=[]
    cells=[]
    for f in [368,414,418,419,422,423]:
        bare=f not in (368,423)
        other=home/f'holdout/{f:04}.png' if bare else previous(4,source(4,f))
        a,b=shot(f),picture(other)
        diff=np.abs(a.astype('f')-b)
        low=cv2.GaussianBlur(a.astype('f')-b,(0,0),3)
        transition.append(dict(frame=f,reference=str(other.relative_to(BASE)),mae=float(diff.mean()),
               peak_code=float(diff.max()),max_blurred=float(abs(low).max()),pixels_over20=int((diff.max(2)>20).sum())))
        cells.extend([(label(f),a),('人物と道具を外した対照' if bare else '元の実カメラ',b),
                      ('絶対差   × 8',np.minimum(255,diff*8).astype('uint8'))])
    grid(output/'holdout.png','04   退場に伴う人物レイヤーの切替とカメラの接続',cells,3,472)
    samples=arc['samples']
    pos=np.array([r['position_m'] for r in samples])
    t=np.array([r['frame'] for r in samples])
    speed=np.linalg.norm(np.gradient(pos,axis=0)*240,axis=1)
    curves(output/'rail.png','04   俯瞰へ入るカメラの実測   1/8コマ刻み',t,[
        ('速さ  m/s',{'実カメラ':speed}),('レンズ  mm',{'焦点距離':[r['lens_mm']for r in samples]}),
        ('露出  EV',{'カメラ':[r['exposure_ev']for r in samples]})],
        [367,377,387,397,407,417,423],'紙面が正対する F423 までを新撮。F424で旧K511に接続。')
    measures=[]
    for f in range(414,plan.BUILT+1):
        record=read(path(f).with_suffix('.json'))
        degrees=record['launch']['degrees']
        a=shot(f)
        axis=film.luminance(a.astype('f'))[70:610,679:787]
        if f==423:mask=axis<66
        measures.append(dict(frame=f,G=global_frame(4,f),K=source(4,f),degrees=degrees,
                             mean_axis=float(axis.mean()),sha256=record['sha256']))
    first=next(r['frame'] for r in measures if r['degrees']>0)
    assert first==plan.LIFT+1 and measures[-1]['degrees']==90
    assert all(a['degrees']<=b['degrees'] for a,b in zip(measures,measures[1:]))
    rows=[]
    for f in range(423,437):
        img=film.luminance(shot(f).astype('f'))[70:610,679:787]
        if f==423:initial=img
        rows.append(dict(frame=f,lightened=int(((img-initial>55)&mask).sum()),median=float(np.median(img[mask]))))
    assert rows[10]['lightened']>100
    data=dict(verified=checked,arc={k:v for k,v in arc.items() if k!='samples'},samples=len(samples),
        holdout=transition,wire_in=plan.WIRE,lift_start=plan.LIFT,first_nonzero=first,ink_probe=rows,
        activation={'onset':global_frame(4,plan.WIRE),'rotation':global_frame(4,first),
                    'full':global_frame(4,plan.BUILT),'skipped':plan.SKIP},motion=measures)
    save(output/'evidence.json',data)
    print('04',data['activation'],rows[3:8],len(checked))


if __name__=='__main__':
    cover(VAULT/'A'/sys.argv[1],*sys.argv[2:])
