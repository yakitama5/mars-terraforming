"""風・踏み込み・投擲。撮影チームとは別に原画と測定値を突合し、連続表示用の図を作る。"""
from panels import *
from plates import book,scripts
from printing import *


def link(folder,kind,path):
    dest=folder/kind
    if not dest.is_symlink():dest.symlink_to(os.path.relpath(path,folder))
    assert dest.resolve()==path and path.is_dir()


def evidence(run,take=S2,control='control02'):
    folder=book('A',run)/'02'
    folder.mkdir(parents=True,exist_ok=True)
    home=VAULT/'scene02'/take
    alternate=home.parent/control
    link(folder,'test',home)
    link(folder,'control',alternate)
    qa=home/'qa'
    scripts(2,take)
    record=read(qa/'audit.json')
    for src,h in record['inputs'].items():
        assert sha(home/src)==h,src
    details={}
    for row in record['frames']:
        f=row['frame']
        path=home/f'frames/{f:04}.png'
        meta=path.with_suffix('.json')
        assert sha(path)==row['sha256'] and sha(meta)==row['meta']
        assert f not in details
        details[f]=read(meta)
    def fetch(f):
        return picture(home/f'frames/{f:04}.png')
    def label(f):
        g=global_frame(2,f)
        return f'F{f}    G{g}   {timecode(g)}'
    def plot(name,header,nums,ncol,w,roi=None,note=''):
        grid(folder/(name+'.png'),header,[(label(f),crop(fetch(f),roi))for f in nums],ncol,w,note)
    foot=read(home/'foot.json')
    impact=foot['sole']
    assert impact['frame']==grass.STRIKE==541 and impact['vertices']>2000 and foot['margin_m']==(grass.MARGIN if take=='gate03' else 0)
    before=list(range(526,541))
    plot('fifteen','02   接地直前の全15コマ',before,3,640,None,
         '連続したF526〜540。画面に入った鼻と右前足、影の移動、穂の変形を区別して確認する。')
    for i in range(3):
        ids=before[i*5:i*5+5]+[541+i if i<2 else 545]
        plot(f'foot-{i+1}','02   足裏と穂の交差部分   1画素＝1画素',ids,2,804,(349,226,804,494),
             '左上から5枚は連続した接地前の原画、最後の1枚は接地後の比較用。')
    plot('seed','02   草の穂から足元へ',[390,420,432,451,468,499,516,526],2,780)
    plot('pollen','02   芒と背景の分離   1画素＝1画素',[420,432,451,468],2,644,(210,0,644,720))
    plot('action','02   足の間から右肩へ   槍を引き、放し、横から追う',
         [542,545,552,560,571,578,585,598,630,649,670,678,685,688,691,697,702,706],3,620)
    plot('throw','02   右肩、槍、獲物の配置   1画素＝1画素',[598,630,649,670,678,688],2,968,(0,77,968,643))
    batch={r['frame']:r for r in foot['rows']}
    measure=[]
    for f in before+[541,541.5,542]:
        d=batch[f]
        layers=d['layers']
        stems=sum(r['stems']for r in layers)
        collapsed=sum(r['fallen']for r in layers)
        outside=sum(r['outside']for r in layers)
        assert outside==0
        if f<=541:
            assert collapsed==0 and max(r['peak_mm'] for r in layers)==0
        measure.append(dict(frame=f,stems=stems,fallen=collapsed,percentage=100*collapsed/stems,
                           maximum=max(r['peak_mm']for r in layers),outside=outside))
    assert batch[540.875]['gap_mm']>0>batch[541]['gap_mm'] and measure[-1]['fallen']>0
    exposure=read(alternate/'exposure.json')
    for r in exposure:
        if r['frame']<=grass.STRIKE:assert max(map(abs,r['keys']+r['nodes']))==0
    t=[r['frame'] for r in exposure]
    first=min(r['frame'] for r in exposure if max(r['keys']+r['nodes'])>0)
    curves(folder/'pressure.png','02   露光内の倒伏の制御値',t,
       [('変形係数',{f'草の層 {j}':[r['keys'][j]for r in exposure]for j in range(4)}),
        ('ノードの最大値',{'5箇所': [max(r['nodes']) for r in exposure]})],range(526,543),
       'F541 の接地を基準に、各露光の開始から終了までを1/8コマごとに検査。')
    chase=read(qa/'tps.json')['rows']
    moments={k:grass.output(getattr(grass,k)) for k in ('TPS','DRAW','SWING','RELEASE')}
    a,b,c,d=moments.values()
    close=[r for r in chase if a<=r['frame']<=b]
    sec=(b-a)/30
    offsets=np.array([r['offset'] for r in close])
    assert 1.5<=sec<=2 and offsets[:,0].min()>0 and offsets[:,1].max()<0
    grip=read(alternate/'grip.json')
    hands={r['frame']:r['slip_mm']for r in grip['rows']}
    assert max(v for t,v in hands.items() if t<=d)<.01<hands[d+.125]
    t=[r['frame']for r in chase]
    curves(folder/'chase.png','02   右肩からカメラまでの位置関係',t,
        [('カメラまでの距離  m',{'右肩':[r['shoulder_m'] for r in chase],'槍の軸':[r['shaft_m']for r in chase]}),
         ('右肩を基準にした位置  m',{title:[r['offset'][j]for r in chase]for j,title in enumerate(('右','前','上'))})],
        [585,a,610,630,b,670,c,d,700,712],
        f'F{a} 肩越し、F{b} 引き始め、F{c} 振り抜き、F{d} 離手。並走 {sec:.2f} 秒。')
    trace=read(home/'trajectory.json')['rows']
    t=np.array([r['frame']for r in trace[:-1]])
    velocity=np.array([r['speed']for r in trace[:-1]])
    slew=np.array([r['angular_speed_deg_s']for r in trace[:-1]])
    assert (velocity[(t>=535.75)&(t<545.25)]==0).all()
    assert velocity[t>=560].min()>0
    curves(folder/'movement.png','02   マクロから股下、並走、投擲、俯瞰へ',t,
        [('実カメラの速度  m/s',{'毎秒30コマ、露光内1/8コマ刻み':velocity}),
         ('角速度  °/s',{'回転':slew}),
         ('レンズ  mm',{'焦点距離':[r['lens']for r in trace[:-1]]}),
         ('合焦  m',{'距離':[r['focus']for r in trace[:-1]]})],
         [370,405,432,451,476,516,541,560,585,598,630,649,678,688,706,724],
         'F535.75〜545.25は接地の対照ができる固定構図。走者と獲物の速度、境界のカメラの連続性は別々に検証。')
    info=dict(camera451=details[451]['camera'],audit=sha(qa/'audit.json'),images=len(details),impact=impact,margin_m=foot['margin_m'],
          timeline=measure,subframes=len(exposure),preceding=sum(r['frame']<541 for r in exposure),
          first_deformation=first,previous_gap_mm=batch[540.875]['gap_mm'],controls=read(alternate/'summary.json'),
          moments=moments,shoulder_s=sec,trace_count=len(trace),min_speed_after_560=float(velocity[t>=560].min()),grip_max_mm=grip['peak_pre_mm'],free_mm=hands[d+.125],
          relative_min=offsets.min(0).tolist(),relative_max=offsets.max(0).tolist(),
          shoulder_m=[min(r['shoulder_m'] for r in close),max(r['shoulder_m']for r in close)])
    if take!='gate03':
        hit=read(qa/'footprint.json')
        assert hit['triangles']>0
        assert all(not q['outliers'] and not q['missed'] for q in hit['layers'])
        areas={}
        for key,subset in [('roots',hit['layers'][:4]),('copies',hit['layers'][4:])]:
            areas[key]={k:sum(q[k]for q in subset)for k in ['roots_total','near','old_circle','triangles','excluded']}
            assert areas[key]['old_circle']==areas[key]['triangles']+areas[key]['excluded']
        sep=read(qa/'separation.json')
        assert sep['source']==sha(home/'trajectory.json')
        assert all(r['min_px']>0 for r in sep['summary'].values())
        assert sep['summary']['heads']['count']==sep['summary']['prey']['count']==b-a+1
        trees=[r for r in sep['macro'] if 420<=r['frame']<=475]
        extra=dict(count=len(trees),nearest=min(q['far_gap_px']for q in trees),at_451=next(q for q in trees if q['frame']==451))
        assert extra['nearest']>0
        info.update(footprint=areas,far_crowns=extra,triangles=hit['triangles'],footprint_sha256=sha(qa/'footprint.json'),
                    separation=sep['summary'],separation_sha256=sha(qa/'separation.json'))
    save(folder/'evidence.json',info)
    print('MEASURED',impact['vertices'],info['moments'],measure[-1],info['shoulder_m'])


if __name__=='__main__':evidence(*sys.argv[1:])
