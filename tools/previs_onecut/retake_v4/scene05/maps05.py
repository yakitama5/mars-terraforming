"""旧版の実カメラと発射台を同じ時計で重ね、本線のカットごとに比較。"""
from proof05 import *
M=HERE/'motion02'
def orbit(qa):
    prior=read(OLD/'cape_entry.json')['state']
    old=read(OLD/'camera.json')['rows']
    q=prior['orientation']
    assert q[1]==q[2]==0.
    r=2*np.arctan2(q[3],q[0])
    R=np.array([[np.cos(r),np.sin(r),0],[-np.sin(r),np.cos(r),0],[0,0,1]])
    trace={r['n']:r for r in read(M/'trace.json')}
    axis=np.radians(94)
    longitudinal=np.array([np.cos(axis),np.sin(axis)])
    normal=np.array([-np.sin(axis),np.cos(axis)])
    def pose(matrix):
        pos=matrix[:3,3]
        return dict(pitch=np.degrees(np.arctan2(-matrix[2,2],matrix[2,1])),side=pos[:2]@normal,range=pos[:2]@longitudinal,
                    height=pos[2],azimuth=np.degrees(np.arctan2(-matrix[0,0],matrix[1,0])),
                    roll=np.degrees(np.arcsin(np.clip(matrix[2,0],-1,1))))
    rows=[]
    for r in old:
        n=r['frame']
        if n<231:continue
        m=np.array(r['camera_world'])
        m[:3,3]-=prior['origin']
        m[:3]=R@m[:3]
        rows.append(dict(n=n,v3=pose(m),v4=pose(np.array(trace[n]['local']))))
    x=[r['n']for r in rows]
    assert x==list(range(231,361))
    series=lambda k:{label:np.array([a[label][k]for a in rows])for label in ['v3','v4']}
    plot(qa/'pitch_vs_v3.png','同じ発射時計 n の実カメラ　射場ローカルの仰角と方位94°の軸からの変位',np.array(x),[
       ('deg',series('pitch')),('deg/s',{k:np.gradient(v)*30 for k,v in series('pitch').items()}),
       ('side m',series('side')),('range m',series('range')),('height m',series('height')),('roll deg',series('roll'))],
       [241,296,305,320,332,338,348])
    dump(qa/'pitch_vs_v3.json',dict(source=sha(OLD/'camera.json'),origin=sha(OLD/'cape_entry.json'),new=sha(M/'trace.json'),rows=rows))
    return rows
def pages(qa,name,title,inputs,size=(640,360),columns=2,rows=4):
    parts=rows*columns
    for j in range(0,len(inputs),parts):
        sheet(qa/f'{name}_{j//parts+1:02}.png',title,[(label,image(folder,f,group))for label,folder,f,group in inputs[j:j+parts]],columns,size)
def walk(take,qa,frames,group='frames'):
    frames=sorted(frames)
    if 0 in frames:
        pages(qa,'bridge','前作終端の15コマと新作の15コマ　同一露光のf0を重複させない',
             [(f'S4  f{636+i}   G{2052+i}',take,i,'previous')for i in range(-14,1)]+
             [(f'S5  f{i}   G{2052+i}',take,i,group)for i in range(1,16)],(504,284),3,5)
    cuts=[('19',1,54,'実寸への組立と離脱'),('20',55,143,'散水と接近'),('21',144,203,'点火と離床'),('22',204,263,'上昇と煙幕')]
    for cut,a,b,title in cuts:
        pages(qa,'cut'+cut,'CUT '+cut+'　'+title,[(f'f{f}    n{f+97}    G{G5+f}',take,f,group)for f in frames if a<=f<=b],(584,329),3,4)
    choices=[17,24,33,47,54,65,84,90,93,103,114,123,134,142,144,147,151,155,163,183,193,199,203,208,213,218,223,228,230,232,235,238,241,244,248,251,255,257,260,261,262,263]
    pages(qa,'versions','左がv3、右が新撮　発射効果時計 n で照合　カメラ軌道は別',
        [(f'{label}   n{f+97}   f{f}',take,f,key)for f in choices if f in frames for label,key in [('v3','v3'),('v4',group)]],(770,433))
    return orbit(qa)
def macro(take,qa):
    for folder in sorted(take.glob('macro_*')):
        frames=sorted(int(p.stem)for p in folder.glob('*.png'))
        title='同じ時刻の本線と検査カメラ　別角度は画面内の散乱光を除外'
        if folder.name in ('macro_inspection','macro_bore'):title='左は本線、右はノズル裏の検査光を追加した別角度　右の照明は検査専用'
        pages(qa,folder.name,title,
          [(f'f{f}    n{f+97}   {key}',take,f,key)for f in frames for key in ['frames',folder.name] if (take/key/f'{f:04}.png').exists()],(760,428),2,3)
def patchview(take,qa,landmarks,group='frames'):
    annotations=[]
    for idx,item in enumerate(next(v for v in landmarks if v['x']==750)['frames']):
        n=item['n']
        raw=image(take,n-97,group)
        points=np.asarray(item['pixels'])
        x,y0=np.rint(points[4]).astype(int)
        rect=(x-65,y0-52,x+65,y0+52)
        guides=raw.copy()
        pen=ImageDraw.Draw(guides)
        for row in landmarks:
            p=np.asarray(row['frames'][idx]['pixels'])
            pen.line([tuple(p[k]) for k in (0,2,8,6,0)],fill='#76eae6' if row['x']==750 else '#d3a353',width=1)
        annotations.extend([(f'n{n}   f{n-97}',raw),(f'{group}',raw.crop(rect)),('surface',guides.crop(rect))])
    for k in range(0,len(annotations),12):
        sheet(qa/f'shell_{group}_{k//12+1}.png','点火前後の上部外板　同一面を追跡　右は照合する7点群の範囲',
             annotations[k:k+12],3,(536,315))
def light(take,qa,frames,group='frames'):
    rows=[];prev=None
    for f in sorted(frames):
        rgb=np.asarray(image(take,f,group))
        lum=y(rgb)
        meta=read(take/f'frames/{f:04}.json')
        hi=(rgb.min(axis=2)>=250)
        rec=dict(f=f,n=f+97,G=f+G5,mean=lum.mean(),max=lum.max(),percentiles=np.percentile(lum,[1,10,50,90,99,99.9]).tolist(),
             bright=int(hi.sum()),white=int((rgb.min(axis=2)==255).sum()),black=int((rgb.max(axis=2)==0).sum()),
             lens=meta['camera']['lens_mm'],exposure=meta['camera']['exposure_ev'],lamps={k:v['power']for k,v in meta['lights'].items()})
        if prev is not None:
            delta=lum-prev
            rec.update(interval=f-rows[-1]['f'],absolute=abs(delta).mean(),delta=delta.mean(),change=delta.std())
        prev=lum;rows.append(rec)
    dump(qa/f'luma_{group}.json',rows)
    x=np.array([r['f']for r in rows]);values=lambda k:np.array([r[k]for r in rows])
    plot(qa/f'luma_{group}.png','原画の輝度と実際の露出　横軸 f　抜粋間は線形表示',x,[
        ('Y',dict(mean=values('mean'),peak=values('max'))),
        ('px',dict(near_white=values('bright'),clipped=values('white'))),
        ('px',dict(black=values('black'))),('mm',dict(focal=values('lens'))),
        ('EV',dict(exposure=values('exposure')))], [16,24,54,84,114,144,203,235,247,260])
    return rows


def hardware(take,qa):
    src=read(take/'fx_check.json')
    q=[r for r in src['rows'] if 150.75<=r['f']<=152.25]
    series=lambda name:{f'toe{i}':[x['jaws'][i][name]for x in q] for i in range(4)}
    plot(qa/'release.png','支持端と遮熱板の実面　横軸 f　距離は正が外側、最後の段は高さ方向の分離',
        np.array([x['f']for x in q]),[('axis mm',series('center')),('lip mm',series('inside')),
        ('z mm',series('gap'))],[151.,151.234375,151.5,151.609375])
    p=[r for r in src['rows'] if r['jets']]
    jets=lambda name:{f'F1-{i}':[x['jets'][i][name]for x in p] for i in range(5)}
    plot(qa/'insertion.png','噴流基部の局所座標　5ベルを個別に追跡　横軸 f',np.array([x['f']for x in p]),
        [('x-y mm',jets('offset_mm')),('axis',jets('direction')),('z m',jets('z_m'))],[144,151.5,203,235,241])
    nums=[int(p.stem)for p in sorted((take/'frames').glob('*.json')) if int(p.stem)>16]
    states=[read(take/f'frames/{f:04}.json')['vfx']for f in nums]
    stream=lambda get:[get(x)for x in states]
    plot(qa/'levels.png','射場と幕を別の時計で更新　縦線は拍と消灯・煙への移行',np.array(nums),[
        ('light',dict(start=stream(lambda x:x['start']),daylight=stream(lambda x:x['day']['sun']))),
        ('water',dict(feed=stream(lambda x:x['pressure']),steam=stream(lambda x:x['quench'].get('gain',0.) if isinstance(x['quench'],dict)else 0.))),
        ('particles',{name:stream(lambda x:x['particles'][i])for i,name in enumerate(('jet','ice','splash'))}),
        ('fire',dict(fire=stream(lambda x:x['thrust']),back=stream(lambda x:x['front']['fire']))),
        ('smoke',dict(steam=stream(lambda x:x['front']['actual_density']),eddy=stream(lambda x:x['front']['actual_mass']),
             absorption=stream(lambda x:x['front']['actual_depth'])))],[24,54,84,114,144,235,247,260])

