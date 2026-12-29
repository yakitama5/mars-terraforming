"""実露光・画像・カメラ・ハンドルの照合。主光路の接線と月面固定の光路は独立に扱う。"""
from panels import *
from printing import *
sys.path.insert(0,str(BASE/'retake_v4/master'))
import motion as m
CAMERA_FIELDS=('camera_world','projection','lens_mm','sensor_mm','sensor_height_mm','focus_m','fstop',
               'dof_enabled','exposure_ev','fov_x_rad','fov_y_rad','position_m','rotation_quaternion_wxyz',
               'shift','clip_m','shutter_frames','shutter_position','view_transform','look')
MATCH_FIELDS=('mars_center_px','mars_diameter_px','title_bounds_px','title_alpha','sun_direction','terminator_px')


def diff(a,b,fields):
    return {k:(0. if a[k]==b[k] else float(abs(np.subtract(a[k],b[k])).max()))for k in fields}


def camera_pair():
    inputs=[VAULT/'scene01'/SKY[i]/'rail.json' for i in (1,2)]
    out,entry=[read(p) for p in inputs]
    assert out['plan']==entry['plan']
    for r in (out,entry):
        assert not any(r['unchanged'].values())
        measured={}
        for k,z in r['post']['channels'].items():
            h=z['knots'][3]
            assert h['interpolation']=='BEZIER' and h['left_type']==h['right_type']=='FREE'
            left=m.slope(h['left'],h['co'],30)
            right=m.slope(h['co'],h['right'],30)
            assert left==z['left']==z['right']==right
            measured[k]=left
        q=[r['post']['channels'][f'rotation_quaternion[{k}]']['knots'][3]['co'][1]for k in range(4)]
        dq=[measured[f'rotation_quaternion[{k}]']for k in range(4)]
        calculated=m.world_spin(np.array(q),np.array(dq))
        assert calculated.tolist()==r['post']['rates']['left'][m.W]
        assert not any(r['post']['delta'].values())
    q=out['post']['rates']['left']
    assert q==out['post']['rates']['right']==entry['post']['rates']['left']==entry['post']['rates']['right']
    t=np.arange(-120,121)/8
    table=lambda r:{k['relative_frame']:k for k in r}
    l,r=table(out['samples']),table(entry['samples'])
    compare=diff(l[0],r[0],CAMERA_FIELDS+MATCH_FIELDS)
    assert max(compare.values())<.0005,compare
    changes={}
    for label,left,right in [('support',l,r),('shutter',table(out['fine']),table(entry['fine']))]:
        assert left.keys()==right.keys()
        keys=CAMERA_FIELDS+('mars_center_px',)
        changes[label]={k:max(diff(left[x],right[x],[k])[k]for x in left)for k in keys}
        assert max(changes[label].values())<.0005,(label,changes)
    timeline={x:(l if x<=0 else r)[x]for x in sorted(l)}
    col=lambda k:np.array([timeline[x][k]for x in t])
    grad=lambda k:m.grad(np.array([timeline[x][k] for x in np.arange(-121,122)/8]))[1:-1]
    screen=grad('mars_center_px')
    assert screen[:,0].max()<0 and screen[:,1].min()>0,(screen.min(0),screen.max(0))
    group=dict(t=t,p=col(m.POSITION),q=col(m.Q),v=col(m.V),w=col(m.W),a=grad(m.V),alpha=grad(m.W),
        field=np.degrees(np.column_stack((col('fov_x_rad'),col('fov_y_rad')))),
        rate=np.degrees(np.column_stack((col('fov_x_rad_s'),col('fov_y_rad_s')))),
        focus=col('focus_m'),exposure=col('exposure_ev'),target=col('mars_center_px'),screen=screen)
    baseline=[]
    files=[OLD/'scene01/final01/handoff.json', OLD/'scene02/shared06/match.json']
    for path,cur,j in zip(files,(l,r),(1,2)):
        ref=read(path)
        prior={x['frame']-(360 if j==1 else 0):x for x in ref['samples']}
        frames=[x for x in t if (x<=0 if j==1 else x>=0)]
        dist={k:max(float(np.linalg.norm(np.subtract(cur[x][k],prior[x][k])))for x in frames)
              for k in MATCH_FIELDS[:-1]}
        baseline.append(dist)
        assert dist['mars_center_px']<.15 and dist['title_bounds_px']<.005
    report=dict(tangent=q,delta=out['post']['delta'],adjacent=changes,same_time=compare,
             one_sided=[r['one_sided']for r in (out,entry)],v4_differences=baseline,
             handles=out['post']['channels'],one_frame=diff(l[0],r[1],MATCH_FIELDS[:-1]))
    return [group],report,inputs+files,'火星の中心'


def make(i,folder):
    folder.mkdir(parents=True,exist_ok=True)
    b=OFFSETS[i]
    if i==1:
        parts,info,sources,label=camera_pair()
    else:
        parts,info,sources,label=m.assemble(i)
        tracefile=OLD/'master/01'/f'{i}{i+1}/motion.json'
        reference_data=read(tracefile)
        assert reference_data['checks']==info and all(sha(OLD/k)==v for k,v in reference_data['inputs'].items())
        sources.append(tracefile)
        assert len(parts)==1 and reference_data['series']==[{k:v.tolist()for k,v in parts[0].items()}]
    x,=parts
    assert len(x['t'])==241 and x['t'][120]==0 and np.all(np.diff(x['t'])==.125)
    assert not any(info['delta'].values())
    summary={}
    for k in ('v','w','a','alpha','screen'):
        y=m.norm(x[k])
        summary[k]=dict(low=float(y.min()),high=float(y.max()),at_low=float(x['t'][y.argmin()]),at_high=float(x['t'][y.argmax()]))
    forward=np.sum(x['v'][1:]*x['v'][:-1],axis=1)
    assert summary['v']['low']>0 and forward.min()>0
    metrics=dict(G=b,subject=label,inputs={str(p.relative_to(BASE)):sha(p)for p in sources},checks=info,
                 summary=summary,stopped=int((m.norm(x['v'])<=0).sum()),minimum_dot=float(forward.min()),
                 series={k:v.tolist()for k,v in x.items()})
    m.charts(folder/'motion.png',f'0{i} → 0{i+1}      {label}',b,parts)
    save(folder/'motion.json',metrics)
    return metrics


def primary(path,s,f):
    if s==6:
        # 月面の撮影カメラの固定区間と金面のガードは同じ軌道であることを実測で示す。
        r=read(path.with_suffix('.json'))
        master=read(previous(6,f).with_suffix('.json'))
        prior=master
        if path.parents[1].name==PROXY[6]:
            # 854×480 の画素比は 1280/1281。煙の積分と粒状性は解像度ごとに同じ原板と照合する。
            # 実カメラとレンズは720pにも厳密一致。垂直画角だけは画素比のfloat丸めを別途測る。
            witness=OLD/f'scene06/preview01/frames/{f:04}.json'
            prior=read(witness)
            assert prior['sha256']==sha(witness.with_suffix('.png'))
            limits={'projection':1.e-6,'sensor_height_mm':1.e-6,'fov_y_rad':3.e-8}
            assert all(change<=limits.get(k,0)for k,change in diff(r['camera'],master['camera'],CAMERA_FIELDS).items())
        assert all(r['camera'][k]==prior['camera'][k]for k in CAMERA_FIELDS)
        if f<=16:
            assert r['optics']==prior['optics']
            return '月面固定と煙の合成'
        return '金面の同一軌道'
    if sun.bridge(s,f) or (s==2 and f==0):
        rail=read(path.parents[1]/'rail.json')
        cam=read(path.with_suffix('.json'))['camera']
        t=f-360 if s==1 else f
        if t>=-15:
            sample=next(r for r in rail['samples']if r['relative_frame']==t)
            assert not any(diff(cam,sample,CAMERA_FIELDS).values())
        return '火星の共通軌道'
    if special(s,f):
        r=read(path.with_suffix('.json'))
        assert s==2 and r['restored'] and f>sun.END
        ref=read(previous(s,f).with_suffix('.json'))['camera']
        assert not any(diff(r['camera'],ref,CAMERA_FIELDS).values())
        return '原寸星野と旧カメラ'
    assert path==previous(s,source(s,f))
    return '旧原画と同一'


def final(stage,index):
    before(stage)
    assert stage in ('B','C')
    wd=book(stage,index)
    rows=read(wd/'frames.json')
    report={}
    for i,b in enumerate(OFFSETS[1:-1],1):
        slab=rows[b-15:b+15]
        seq=f'{i}{i+1}'
        home=wd/seq
        clip=read(home/'excerpt.json')
        assert clip['sha256']==sha(home/'boundary.mp4')
        assert clip['yuv']==[r['yuv_sha256']for r in slab]
        evidence=[]
        for r in slab:
            g,s,f=r['G'],r['scene'],r['frame']
            assert r['k']==g-1 and r['old_G']==g-b+OLD_OFFSETS[i]
            src=BASE/r['input']
            assert sha(src)==r['input_hash'] and sha(src.with_suffix('.json'))==r['receipt']
            link=primary(src,s,f)
            evidence.append(dict(G=g,scene=s,frame=f,old=r['old_G'],route=link,source=r['input_hash'],display=r['yuv_sha256']))
        metrics=make(i,home)
        start=read(home/'excerpt.json')
        base=wd/'decoded'
        items=[(f"G{r['G']}   F{r['frame']}   {r['G']-b:+d}",picture(base/f"{r['G']:04}.png"))for r in slab]
        grid(home/'transition.png',f'0{i} → 0{i+1}     {metrics["subject"]}',items,5,425,'上半分が送り15コマ、下半分が受け15コマ。検査専用の同時刻は結合しない。')
        grid(home/'edge.png',f'0{i} → 0{i+1}     境界の前後3コマ',items[12:18],2,items[0][1].shape[1])
        local=rows[b-31:b+30]
        signals=[('フレーム間差  8 bit',{'Y 差分平均':[r['delta'] for r in local]}),
                 ('オプティカルフロー  px/f', {tag:[r['optical_px'][k] for r in local] for k,tag in enumerate(['中央値','上位10%の下限','上位1%の下限'])})]
        curves(home/'image-speed.png',f'0{i} → 0{i+1}     復号した画の変化量',[r['G']for r in local],
               signals,[b+k for k in range(-30,31,5)],'実カメラの接線とは別に、画面に現れる動きと光量を確認する。')
        report[seq]=dict(G=b,clip=start['sha256'],source=sha(home/'motion.json'),frame_count=len(slab),
                    c1=metrics['checks']['delta'],velocity=metrics['summary']['v'],stops=metrics['stopped'],
                    cut_delta=slab[15]['delta'],optical_px=slab[15]['optical_px'],frames=evidence)
        print(seq,metrics['summary']['v'],slab[15]['delta'])
    path=VAULT/f'scene06/native{S6}/fixed.json'
    fixed=read(path)['720']
    assert fixed['max_mm']==fixed['max_px']==0 and fixed['count']==885 and len(fixed['probes'])==9
    assert np.array_equal(fixed['measures'],np.column_stack((np.arange(-130,755)/8,np.zeros((885,2)))))
    curves(wd/'56/fixed.png','05 → 06   月面光路の実測',np.arange(-130,755)/8,
        [('移動距離  mm',{'変位 0.000 mm':np.zeros(885)}),('投影差  px',{'最大差 0 px':np.zeros(885)})],
        [-15,0,15,30,45,60,75,94],f'F0 = G{OFFSETS[5]}。F94 = G{OFFSETS[5]+94}。地表9点。煙の主光路と別に計測。')
    save(wd/'56/fixed.json',dict(source=sha(path),**fixed))
    save(wd/'continuity.json',report)


if __name__=='__main__':final(*sys.argv[1:])
