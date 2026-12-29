"""月面の人物と背景の間に空が残るか、手や旗が隠れないか。中心時刻の頂点と半コマ間隔の遮蔽は別に測る。"""
from framing import *


def outline(g):
    return np.stack([g.min(0),g.max(0)]).tolist()


def edges(g):
    a,b=outline(g)
    return [a[0],a[1],1280.-b[0],720.-b[1]]


def analyze(out,number):
    path=out/'plates/frames'
    views=read(MOON/f'sight{number}/visibility.json')
    active=[r for r in views if r['t']>=116]
    clear=min(r['visible']/r['rays']for r in active)
    assert clear==1.
    flaggap=min(r['boxes']['flag'][0][0]-r['bounds'][1][0]for r in active)
    assert flaggap>0
    sky={r['t']:r for r in views}
    lm,_,rig=model()
    late=MOON/'space03'
    info=read(late/'scene.json')
    assert info['source']==rig['source'] and info['actors']==sha(late/'actors.npz')
    assert info['script']==sha(SRC/'scene06/distance.py')
    assert info['start']==rig['end']+1
    frames=sorted(int(p.stem) for p in path.glob('*.json') if 116<=int(p.stem)<=360)
    assert set(range(116,242))<=set(frames)
    rows=[]
    samples=[121,130,143,149,153,159,165,169,172,178,188,194,208,212,219,230,241,255,275,289,305,320,340,360]
    tiles=[]
    for folder,meta in [(RIG,rig),(late,info)]:
        with np.load(folder/'actors.npz')as archive:
            models={k:archive[k]for k in ['suit','helmet','visor','flag']}
        for f in frames:
            if not meta['start']<=f<=meta['end']:continue
            cam=read(path/f'{f:04}.json')['camera']
            o={k:hull(v[f-meta['start']],cam)for k,v in models.items()}
            suit=cv2.convexHull(np.vstack([o[k]for k in ('suit','helmet','visor')]).astype('f'))[:,0].astype(float)
            lander=hull(lm,cam)
            eye=sky[f]
            # 物体を包む凸包が離れていれば、実際の投影輪郭は少なくともこれだけ離れる。
            d=distance(lander,suit)
            dx=float(suit[:,0].min()-lander[:,0].max())
            rows.append(dict(f=f,lander_crew_px=d,lateral_px=dx,lander=outline(lander),suit=outline(suit),
                flag=outline(o['flag']),earth=eye['bounds'],post_globe_px=eye['boxes']['flag'][0][0]-eye['bounds'][1][0],
                frame_px={k:edges(c)for k,c in [('lander',lander),('suit',suit),('flag',o['flag'])]}))
            if f not in samples:continue
            z=picture(out/f'film/{f:04}.png')
            for contour,bgr in [(suit,(235,224,119)),(lander,(53,156,239)),(o['flag'],(165,219,117))]:
                cv2.polylines(z,[np.rint(contour).astype('i')],True,bgr,2,cv2.LINE_AA)
            p,q=np.rint(eye['bounds']).astype('i')
            cv2.rectangle(z,p,q,(195,127,237),2)
            tiles.append((f'F{f}   船体と宇宙服  {d:+.1f} px',z))
    assert len(samples)==len(tiles)
    reservations={}
    for lo,hi in [(116,241),(130,189),(143,153),(165,172),(208,219),(241,320),(321,344),(345,360)]:
        interval=[r for r in rows if lo<=r['f']<=hi]
        reservations[f'{lo}..{hi}']=dict(samples=len(interval),
              min_hull_px=min(r['lander_crew_px']for r in interval),min_lateral_px=min(r['lateral_px']for r in interval),
              min_frame_px={k:min(min(r['frame_px'][k])for r in interval) for k in ['lander','suit','flag']})
    assert reservations['116..241']['min_lateral_px']>0
    assert min(reservations['130..189']['min_frame_px'].values())>0
    for first in [0,12]:
        grid(out/f'blocking-{first//12+1}.png','06   着陸船と宇宙服、旗の実輪郭を含む外接線と地球のサンプル領域',
             tiles[first:first+12],3,550,'橙が着陸船、水色が飛行士、緑が旗、紫が地球。負値なら外接線内が重なるため原寸画で確認する。')
    ts=[r['f']for r in rows]
    curves(out/'backdrop.png','06   地球の位置と着陸船までの空間',ts,[
        ('画面上の位置  px',{'地球 X':[sky[f]['center'][0]for f in ts],'地球 Y':[sky[f]['center'][1]for f in ts]}),
        ('左右の余白  px',{'宇宙服左辺 − 着陸船右辺':[r['lateral_px']for r in rows],
                                      '竿の左辺 − 地球の右辺':[r['post_globe_px']for r in rows]})],
        [116,130,143,153,165,172,184,194,208,219,230,241,255,275,289,305,320,340,360],
        'F241までは連続した全整数コマ。F242からは撮影した代表コマ。地球の遮蔽は別途、全区間0.5コマ刻みで測定。')
    mid=landscape(number)
    save(out/'terrain.json',mid)
    outdata=dict(terrain={k:v for k,v in mid.items() if k!='series'},valid_from=116,visible_fraction=clear,rays=sum(r['rays']for r in active),step=.5,
           dates=len(active),min_flag_earth_px=flaggap,
           first_glimpse=next(r['t']for r in views if r['visible']>0),samples=reservations)
    save(out/'blocking.json',dict(**outdata,rows=rows,body=[rig,info]))
    return outdata


def landscape(number):
    # 地球を半径7.02 mの球で包む。球への全視線が入る水平・垂直の接線で、
    # 地形の各四角形上端と、着陸船の座標箱右端との余白を求める。
    with np.load(MOON/'bed02/floor.npz')as a:
        axis=np.asarray(a['a'],float)
        z=np.asarray(a['z'],float)
        rise=float(max(0.,a['delta'].max()))
    with np.load(RIG/'lm.npz')as mesh:
        lm=np.vstack([mesh[k]for k in mesh.files])
    low,high=lm.min(0),lm.max(0)
    centers=np.asarray(read(MOON/f'native{number}/orbit.json')['actual']['rows'])
    series=[]
    assert np.all(np.diff(axis)>0)
    for t,x,y,h,az in centers:
        if t<114.5 or t*2%1:continue
        dx,dy,dz=24.-x,300.-y,48.5-h
        middle=np.arctan2(dx,dy)
        span=np.arcsin(7.02/np.hypot(dx,dy))
        left,right=np.tan([middle-span,middle+span])
        slope=np.tan(np.arctan2(dz,dy)-np.arcsin(7.02/np.hypot(dz,dy)))
        assert 0<left<right and slope>0
        first=x+(low[1]-y)*left-high[0]
        a=np.arange(np.searchsorted(axis,y)-1,np.searchsorted(axis,307.02))
        yn=np.maximum(0.,axis[a]-y)
        yf=axis[a+1]-y
        i=np.searchsorted(axis,x+left*yn)-1
        j=np.searchsorted(axis,x+right*yf)+1
        assert i.min()>=0 and j.max()<len(axis)
        # 上面は4隅の最大値を超えない。旗の圧入による盛り上がりの最大値を全区間に見込む。
        b=np.array([z[k:k+2,m:n].max()for k,m,n in zip(a,i,j)])
        b+=rise
        clearance=h+yn*slope-b
        series.append(dict(t=t,terrain_m=float(clearance.min()),lm_m=float(first),
                          angular_rad=float((np.arctan(slope)-np.arctan2(b-h,np.where(b>=h,yn,yf))).min())))
    assert min(min(r[k]for r in series)for k in ('terrain_m','lm_m','angular_rad'))>0
    return dict(terrain_m=min(r['terrain_m'] for r in series),lander_m=min(r['lm_m']for r in series),
        terrain_rad=min(r['angular_rad'] for r in series),radius=7.02,soil_rise_m=rise,tests=len(series),series=series)
