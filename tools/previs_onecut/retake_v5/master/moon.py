"""月面の比較用原寸画、固定区間、接地面、姿勢、地球の遮蔽、周回角を撮影データから採取。"""
from clockwork import *
from panels import *
import emulsion
from plates import moon_view,REDESIGN


def contacts(path):
    data=read(path/'data.json')
    reference={r['t']:r for r in read(OLD/'scene06/measure06/data.json')}
    report={'count':len(data)}
    for side,release in [('Right',153),('Left',169)]:
        m=[r[side]for r in data if 94<=r['t']<=release]
        wrists=np.array([r['wrist']for r in m])
        minimum=[r[side]['boot_mm'] for r in data]
        report[side]=dict(points=len(m),grip_max_mm=float(np.linalg.norm(wrists-wrists[0],axis=1).max()*1000),
                          min_sole_mm=min(minimum),max_sole_mm=max(minimum),intersections=sum(r['hit']for r in m),
                          inside=sum(r['inside']for r in m),
                          angles_vs_v4=max(float(abs(np.subtract(r[side]['angles'],reference[r['t']][side]['angles'])).max()) for r in data if r['t']in reference))
    radio=[r for r in data if 208<=r['t']<=219]
    gaps=[r['seat']['gap_mm'] for r in radio]
    report.update(radio_samples=len(radio),pad_min_mm=min(gaps),pad_max_mm=max(gaps),
                  press_mm=max(r['seat']['pressure_mm'] for r in radio),
                  radio_hit=sum(r.get('control_hit',0) for r in data),
                  max_bone_mm=max(r['pose_error_mm'] for r in data),
                  collisions={k:max(r['overlap'][k]for r in data) for k in data[0]['overlap']})
    return report


def horizon(home,output):
    data=read(home/'visibility.json')
    t=np.array([r['t']for r in data])
    visible=np.array([r['visible']/r['rays']for r in data])
    sky=np.array([r['outside']/r['rays']for r in data])
    gap=np.array([r['edge_px']for r in data])
    group=(t>=121)&(t<=190)
    broad=(t>=255)&(t<=305)
    contact=(t>=208)&(t<=219)
    # F103〜104.5 はヘルメット頂点が撮影面の後ろを通るため、その区間に投影距離は定義できない。
    z=t>=105
    curves(output/'visibility.png','06   地球の見え方と竿の位置関係',t[z],
        [('地球の投影面積  %',{'見える':100*visible[z],'画面外':100*sky[z],'前景の遮蔽':100*(1-visible[z]-sky[z])}),
         ('竿とヘルメット  px',{'外接領域の隙間':gap[z]})],
        [105,116,130,143,153,165,175,190,208,219,241,255,275,289,305,330,360],
        '地球上の517本を0.5コマ刻みで測定。F103〜104.5は画面外で投影が定まらないためグラフはF105から。')
    if home.name=='sight09':
        lines={}
        use=(t>=114)&(t<=221)
        for label,take in [('A 01','sight04'),('A 02','sight07'),('A 03','sight09')]:
            rows=read(home.parent/take/'visibility.json')
            assert [r['t']for r in rows]==list(t)
            lines[label]=np.array([100*r['visible']/r['rays']for r in rows])[use]
        curves(output/'occlusion.png','06   遮蔽の推移と離手',t[use],
            [('見える地球の割合  %',lines),('地球の右端から竿まで  px',{'A 03':np.array([
              r['boxes']['flag'][0][0]-r['bounds'][1][0] for r in data])[use]}),
             ('ヘルメットと竿の間隔  px',{'A 03':gap[use]})],
            [114,120,130,136,143,149,153,159,165,169,172,175,182,190,194,200,206,212,219],
            '地球が初めて現れる直前から通信まで。0.5コマ刻み。直前2回の撮影を同じ投影条件で再集計。')
    return dict(count=len(data),rays=data[0]['rays'],min_gap_px=float(gap[group].min()),
        press_visibility=float(visible[(t>=143)&(t<=153)].min()),narrowest=float(t[group][gap[group].argmin()]),globe_in_wide_min=float(visible[broad].min()),
        wide=[255,305],radio_visibility=[float(visible[contact].min()),float(visible[contact].max())])


def optics(output,home,number):
    cfg=read(home/'camera.json')
    assert cfg['shutter']==[True,.5,'CENTER'] and cfg['denoiser']=='OPENIMAGEDENOISE' and cfg['oidn_gpu']
    assert cfg['device']=='GPU' and cfg['resolution']==[1280,720,100] and cfg['blender']=='5.3.1'
    assert all(sha(BASE/k)==v for k,v in cfg['sources'].items())
    static=read(home/'fixed.json')
    fixed={}
    for key,d in static.items():
        rows=np.array(d['measures'])
        assert d['count']==885 and d['max_mm']==d['max_px']==0
        assert np.array_equal(rows[:,0],np.arange(-130,755)/8) and not rows[:,1:].any()
        fixed[key]={k:d[k]for k in ['count','max_mm','max_px']}
    geom=read(VAULT/'scene06/bed02/geometry.json')
    projectiles=read(VAULT/'scene06/flights02/evidence.json')
    assert geom['terrain']==projectiles['ground']==sha(VAULT/'scene06/bed02/floor.npz')
    assert projectiles['n']==239340 and projectiles['gravity']==1.62
    assert min(r['born']['min']for r in projectiles['classes'])>94
    hit=read(home/'contact.json')
    assert hit['first_frame']==94 and hit['open_gap_mm']>0>hit['close_gap_mm']
    assert 94<=hit['first_contact']<94.00001
    assert read(home/'track.json')==read(OLD/'scene06/final01/track.json')
    assert read(home/'handles.json')['post']==read(OLD/'scene06/final01/handles.json')['post']
    orbit=read(home/'orbit.json')
    actual=orbit['actual']
    p=np.array(actual['rows'])
    t=p[:,0]
    speed=np.linalg.norm(np.gradient(p[:,1:4],axis=0)*240,axis=1)
    az=p[:,4]
    assert speed[(t>=121)&(t<=360)].min()>0
    curves(output/'rail.png','06   飛行士の骨盤の真下を軸にしたカメラ位置',t,
        [('方位  °',{'骨盤の周りの方位角':az}),
         ('距離  m',{'水平距離':np.linalg.norm(p[:,1:3]-orbit['pivot'],axis=1),'高さ':p[:,3]}),
         ('速さ  m/s',{'実カメラ':speed})],
        [94,106,124,143,153,169,188,208,219,245,266,292,318,344,360],
        '依存グラフを1/8コマ刻みで評価。第1接地は F94。F344 から旧版と同一の接続カメラ。')
    idx=(t>=121)&(t<=344)
    rec=dict(camera=sha(home/'camera.json'),fixed=fixed,contact=hit,ground=geom,
             particles=projectiles['n'],gravity=projectiles['gravity'],
             pivot=orbit['pivot'],sweep=float(np.ptp(az[idx])),angle169to292=actual['sweep_deg'],
             near=float(t[idx][az[idx].argmax()]),far=float(t[idx][az[idx].argmin()]),
             speed121to360=float(speed[t>=121].min()),track=sha(home/'track.json'))
    for key,method in [('biomechanics',contacts),('sight',horizon)]:
        folder=VAULT/'scene06'/f'{key}{number}'
        assert read(folder/'sources.json')['sources']['orbit.py']==sha(SRC/'scene06/orbit.py')
        if number!='03':assert read(folder/'sources.json')['sources']['reframe.py']==sha(SRC/'scene06/reframe.py')
        if number in REDESIGN:
            mod=REDESIGN[number]+'.py'
            assert read(folder/'sources.json')['sources'][mod]==sha(SRC/'scene06'/mod)
        assert read(folder/'sources.json')['ground']==geom['terrain']
        rec[key]=method(folder)if key=='biomechanics' else method(folder,output)
    return rec


def stills(output,home,number):
    path=lambda f:home/f'frames/{f:04}.png'
    raw=lambda f:picture(path(f))
    def take(f):
        proof=output/f'film/{f:04}.png'
        if not proof.is_file():
            png(proof,film.develop(raw(f),f))
        return picture(proof)
    def label(f):
        g=global_frame(6,f)
        return f'F{f:03}   G{g}   {timecode(g)}'
    def page(name,heading,frames,cols,width,roi=None,caption=''):
        grid(output/f'{name}.png',heading,[(label(f),crop(take(f),roi))for f in frames],cols,width,caption)
    films=[]
    for path_in in sorted((home/'frames').glob('*.png')):
        f=int(path_in.stem)
        info=read(path_in.with_suffix('.json'))
        assert info['identity']==sha(path_in.resolve().parents[1]/'camera.json') and info['sha256']==sha(path_in)
        old=read(previous(6,f).with_suffix('.json'))
        for k,v in info['body']['geometry'].items():
            if not k.startswith('Lunar surface'):assert v==old['body']['geometry'][k],(f,k)
        for k in ['press','sun','sky','lights']:
            assert info['body'][k]==old['body'][k],(f,k)
        assert info['optics']==old['optics']
        if f<=101 or f>=345:assert info['camera']==old['camera']
        if int(number)>=9:take(f)
        films.append(dict(frame=f,sha256=info['sha256'],first_layer=info['body']['dust']['count'],
                          press=info['body']['press']))
    report=dict(capture=films,comparisons=[])
    if (home/'frames/0172.png').is_file():
        for f in range(133,213):take(f)
    page('settle','06   砂の静止、旗先と飛砂',[1,9,14,20,29,45,66,85,89,92,93,94,95,96,97,98,100,104,108,113],4,434)
    page('contact','06   第一接地   毎コマ',range(89,105),4,426,(231,152,628,553),'中心時刻で接地する F94 とその前後。粒状を含む本仕上げ。')
    page('sand-native','06   先端が押し分ける砂   等倍',[45,85,92,93,94,95,96,97,98],3,526,(224,308,526,384))
    page('press','06   二度目の圧入と荷重移動   毎コマ',range(133,155),5,309,(298,5,614,714))
    page('grip','06   両手の持ち替えと解放   等倍',[130,136,143,149,153,159,165,169,173,178,184,195],
         3,535,(335,76,535,466))
    page('radio','06   胸元への指の動き   毎コマ',range(203,222),5,313,(290,55,640,621))
    page('radio-native','06   通信の前後   等倍',[202,206,208,212,219,224],2,690,(277,43,690,607))
    page('orbit','06   回り込みと金面への寄り',
          [113,120,124,130,136,143,153,163,169,181,188,195,202,208,212,219,228,241,255,261,270,276,289,305,319,330,340,345,355,360],5,354)
    page('wide','06   全景と地球',[241,255,261,265,270,276,280,289,292,305],2,705)
    page('read-small','06   幅240 pxでの読み取り',
          [14,45,94,98,110,124,136,149,153,163,169,188,202,208,212,219,228,241,255,270,289,319,345,360],6,240)
    for j,ts in enumerate([[45,94,98,136,153],[171,195,212,219,241],[255,270,289,319,360]]):
        cells=[]
        for t in ts:
            cells.extend([(f'v4   F{t}',picture(previous(6,t))),(f'v5   {label(t)}',take(t))])
        grid(output/f'before-{j+1}.png','06   左がv4、右がv5   同一の身振り、同一の照明',cells,2,640)
    cells=[]
    for t in [93,98,136,143,146,153]:
        a=raw(t)
        witness=home/f'nodust/{t:04}.png'
        assert read(witness.with_suffix('.json'))['camera']==read(path(t).with_suffix('.json'))['camera']
        b=picture(witness)
        delta=cv2.absdiff(a,b)
        rect=(57,101,872,610) if t<120 else(365,447,640,273)
        da=crop(delta,rect)
        report['comparisons'].append(dict(t=t,region=rect,n=int((da.max(2)>15).sum()),
                                          max=int(da.max()),mean=float(da.mean())))
        cells.extend([(f'F{t}   本編の原板',a),('飛砂なし',b),('絶対差 × 5',cv2.convertScaleAbs(delta,alpha=5.))])
    grid(output/'dust.png','06   飛砂を外した対照   フィルターの追加前',cells,3,499)
    variants=[('tips',94),('boots',136),('console',206),('console',212),('console',219)]
    cells=[(f'F{t}   {name}',picture(home/f'{name}/{t:04}.png'))for name,t in variants]
    grid(output/'reverse.png','06   別角度   旗先、両足、胸元',cells,2,736)
    return report


def build(out,number):
    folder=out/'06'
    home=moon_view(number,folder)
    folder.mkdir(exist_ok=True,parents=True)
    film_stats=emulsion.inspect(folder,home,emulsion.TESTS)
    data=optics(folder,home,number)
    data.update(stills(folder,home,number),film=film_stats['algorithm'])
    if number in REDESIGN:
        from framing import report
        data['silhouettes']=report(out.name)
        assert data['sight']['press_visibility']==1.
        assert data['sight']['globe_in_wide_min']==1.
        assert data['sight']['radio_visibility']==[1.,1.]
        for i,first in enumerate([133,149,165,181,197]):
            seq=list(range(first,first+16))
            tiles=[(f'F{f}   G{global_frame(6,f)}',picture(folder/f'film/{f:04}.png')) for f in seq]
            grid(folder/f'pass-{i+1}.png','06   手元、着陸船と地球の動き   連続16枚',tiles,4,475)
    if int(number)>=9:
        if number=='09':
            matrix=[]
            for f in [143,153,165,169,171,212,255,289]:
                for group in ['01','02',out.name]:
                    img=picture(VAULT/f'A/{group}/06/film/{f:04}.png')
                    matrix.append((f'F{f}   A {group}',img))
            grid(folder/'arc-history.png','06   圧入から通信へ、地球と着陸船の見え方',matrix,3,597,
                 '左から審査用の第1回、第2回、第3回。同時刻で旗や飛行士を動かさず、レールを引き直した。')
        from skyspace import analyze
        data['backdrop']=analyze(folder,number)
        for group,first,count in [('emerge',103,30),('depart',213,30),('switch',159,20)]:
            seq=list(range(first,first+count))
            tiles=[(f'F{f}   G{global_frame(6,f)}',picture(folder/f'film/{f:04}.png')) for f in seq]
            grid(folder/f'{group}.png','06   旗の左に回り込む地球、背中の奥の着陸船',tiles,5,413)
        for j,keys in enumerate([[130,137,143,149,153,159,165,169,172,179,184,194],
                                 [206,212,219,230,245,255,265,275,289,305,320,334]]):
            tiles=[(f'F{f}   G{global_frame(6,f)}',picture(folder/f'film/{f:04}.png'))for f in keys]
            grid(folder/f'space-{j+1}.png','06   宇宙服と背景、軸の左右の余白',tiles,3,677)
    save(folder/'evidence.json',data)
    print('MEASURED',data['sight'],data['biomechanics'],data['sweep'],data['speed121to360'],data['comparisons'])


if __name__=='__main__':
    build(VAULT/'A'/sys.argv[1],sys.argv[2])
