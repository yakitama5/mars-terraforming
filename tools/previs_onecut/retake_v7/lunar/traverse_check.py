"""通話と全景の大きさ、端のつながり、実際に画面に残ったものを比較する。"""
import argparse
import json
import cv2
import numpy as np
from quality import ASSETS,ROOT,read,sha,view,stamp,gold,summary,S
import soil_cache
soil_cache.install()
from traverse_rail import FIRST,LAST,LEFT,RIGHT,path

BOARD = ASSETS/'scene06/Landing01'
PANELS = ((179,190,202,212),(221,232,249,264),(280,298,314),(327,338,344))


def write(p,record):
    p.write_text(json.dumps(record,indent=2,ensure_ascii=False,allow_nan=False))


def derivative_test(t,original,alt):
    """接続部で各変数の位置・速度・加速度を、撮影前の倍精度制御点から照合。"""
    checks = []
    for frame in (179.5,202.,316.,343.5):
        j = t.searchsorted(frame)
        def fit(rows,offset):
            values = rows[j+offset]
            # 近傍7点から微分値を得る。時刻の単位を 秒 に変換。
            poly = np.polynomial.polynomial.polyfit(offset/8.,values,6)
            return poly[:3]*np.array([1.,30.,1800.])[:,None]
        left = fit(alt,-np.arange(7))
        right = fit(alt,np.arange(7))
        if frame in (179.5,343.5):
            # 継承開始のF344をまたぐ差分は取らず、共有軌道上の±3点を使う。
            anchor = fit(original,np.arange(-3,4))
            if frame==179.5:
                left = anchor
            else:
                right = anchor
        err = np.abs(left-right)
        assert np.all(err.max(axis=1)<[1.e-10,1.e-8,1.e-5]),(frame,err)
        checks.append(dict(frame=frame,max_abs_by_order=err.max(axis=1).tolist(),
                           delta=err.tolist()))
    return checks


def metrics(t,rows):
    select = (t>=LEFT)&(t<=RIGHT)
    magnification = rows[:,5]/(rows[:,6]*S)
    grad = lambda a: np.gradient(a,1./240,axis=0)
    norm = lambda a: np.linalg.norm(a,axis=1)
    speed = norm(grad(rows[:,:3]))
    acceleration = norm(grad(grad(rows[:,:3])))
    angular = np.degrees(norm(grad(rows[:,3:5])))
    log_size = grad(np.log(magnification))/30.
    def extreme(x):
        v = x[select]
        return dict(min=float(v.min()),at_min=float(t[select][v.argmin()]),
                    max=float(v.max()),at_max=float(t[select][v.argmax()]))
    sizes = extreme(magnification)
    sizes['ratio'] = sizes['max']/sizes['min']
    return dict(lens_over_focus=sizes,delta_log_size_frame=extreme(log_size),
                speed_m_s=extreme(speed),accel_m_s2=extreme(acceleration),
                pan_tilt_deg_s=extreme(angular),markers=[
                    dict(frame=f,lens_over_focus=float(magnification[t==f][0]),
                         camera=rows[t==f][0].tolist(),speed_m_s=float(speed[t==f][0]))
                    for f in (179,180,202,210,212,232,249,264,280,288,298,314,327,338,343,344,360)])


def graph(t,a,c,dest):
    sel = (t>=179)&(t<=360)
    x = t[sel]
    panel = np.full((646,1232,3),[29,26,22],np.uint8)
    xx = lambda f: int(round(80+(f-179)*6.))
    def label(text,x,y,color=(196,197,202),size=.51):
        cv2.putText(panel,text,(x,y),cv2.FONT_HERSHEY_SIMPLEX,size,color,1,cv2.LINE_AA)
    colors = [(143,142,236),(180,223,128)]
    label('A   Landing01',674,29,colors[0],.63)
    label('C   Traverse01',895,29,colors[1],.63)
    for i,(title,top,hi,div) in enumerate([
            ('lens (mm) / focus (m)',64,1.1,.2),('m / s',345,2.8,.5)]):
        yy = lambda v: int(round(top+224-224*v/hi))
        label(title,80,top-14,size=.59)
        for tick in np.arange(0.,hi,div):
            y = yy(tick)
            cv2.line(panel,(xx(179),y),(xx(360),y),(57,54,53))
            label(f'{tick:.1f}',31,y+5)
        for f in (179,190,210,230,250,270,290,310,330,344,360):
            line=(82,84,96) if f in (179,344) else (48,48,45)
            cv2.line(panel,(xx(f),top),(xx(f),yy(0)),line)
            label(str(f),xx(f)-14,yy(0)+20)
        for rows,color in zip((a,c),colors):
            curve = (rows[:,5]/(rows[:,6]*S) if i==0 else
                     np.linalg.norm(np.gradient(rows[:,:3],1/240,axis=0),axis=1))
            pts = np.array([(xx(f),yy(v)) for f,v in zip(x,curve[sel])],dtype='i')
            cv2.polylines(panel,[pts],False,color,2,cv2.LINE_AA)
    label('F179 .. 360             30 fps             0.5 f / CENTER             F344 .. 360 shared',80,628)
    assert cv2.imwrite(str(dest/'rail.png'),panel)


def design(dest):
    source = np.array(read(BOARD/'rail.json')['samples'])
    t,a = source[:,0],source[:,1:]
    c = path(t,a)
    exterior = (t<=LEFT)|(t>=RIGHT)
    assert np.array_equal(a[exterior],c[exterior])
    changed = [f for f in range(1,361) if not np.array_equal(
        a[abs(t-f)<=.25],c[abs(t-f)<=.25])]
    assert changed==list(range(FIRST,LAST+1))
    old,alt = metrics(t,a),metrics(t,c)
    assert 1.5<alt['lens_over_focus']['ratio']<1.85
    assert alt['delta_log_size_frame']['min']>old['delta_log_size_frame']['min']/2.
    assert alt['speed_m_s']['max']<old['speed_m_s']['max']
    assert alt['pan_tilt_deg_s']['max']<old['pan_tilt_deg_s']['max']
    assert alt['speed_m_s']['min']>.1
    plan = dict(changed=[FIRST,LAST],total=len(changed),outer_exact=int(exterior.sum()),
                source=sha(BOARD/'rail.json'),a=old,c=alt,
                c2=derivative_test(t,a,c),
                variables=['x','y','z','yaw','pitch','lens','focus','fstop'],
                note='倍精度の設計軌道を検査。Blenderの実キーは元と同じ1/8コマ間隔の線形補間。')
    write(dest/'plan.json',plan)
    graph(t,a,c,dest)
    print('VERIFIED rail',len(changed),'frames',old['lens_over_focus'],alt['lens_over_focus'])
    return t,c,plan


def periods(samples,hit):
    frames = sorted(set(round(d['time'])for d in samples if hit(d)))
    spans = []
    for f in frames:
        if not spans or f>spans[-1][1]+1:
            spans.append([f,f])
        else:
            spans[-1][1] = f
    return spans


def coverage(folder,t,c):
    data = read(folder/'projection.json')
    entries = data['samples']
    assert len(entries)==498
    assert np.allclose([s['time']for s in entries],
                       (np.arange(179,345)[:,None]+[-.25,0.,.25]).ravel())
    assert len(set(s['exposure']for s in entries))==1
    lens = []
    for s in entries:
        row = c[t==s['time']][0]
        lens.append(np.abs(row[5:8]-[s['lens'],s['focus']/S,s['aperture']*S]))
        if 'geometry' in s:
            record = read(BOARD/'frames'/f"{int(s['time']):04}.json")['body']['geometry']
            for key,digest in s['geometry'].items():
                assert record[key]['geometry']==digest,(s['time'],key)
    errors = np.max(lens,axis=0)
    assert np.all(errors<[1e-5,1e-5,1e-5]), errors
    def margin(s,key):
        (x,y),(u,v) = s[key]
        return min(x,y,1280-u,720-v)
    def separation(a,b):
        return max(a[0][0]-b[1][0],b[0][0]-a[1][0],a[0][1]-b[1][1],b[0][1]-a[1][1])
    def low(selector):
        s = min(entries,key=selector)
        return [selector(s),s['time']]
    distances = {}
    for key in ('earth','top','cloth','emblem','left','right','helmet','visor'):
        distances[key] = low(lambda s:margin(s,key))
        assert distances[key][0]>0.,(key,distances[key])
    for key in ('module','suit','plss','helmet','visor','top'):
        distances['earth_'+key] = low(lambda s:separation(s[key],s['earth']))
    cuts = {k:periods(entries,lambda s:margin(s,k)<0)
            for k in ('module','suit','boots','plss','shadow')}
    no_boot = periods(entries,lambda s:s['boots'][0][1]>=720)
    no_shadow = periods(entries,lambda s:s['shadow'][0][1]>=720 or s['shadow'][0][0]>=1280)
    # 通話から戻る全景で、両手と靴、旗、地球を確保する。
    assert all(margin(s,'boots')>0 and margin(s,'suit')>0
               for s in entries if 259.75<=s['time']<=310.25)
    return dict(count=len(entries),geometry_samples=sum('geometry' in s for s in entries),
                minimum_px_at_time=distances,clipped=cuts,boots_below_frame=no_boot,
                shadow_beyond_edge=no_shadow,counts=data['counts'],
                max_lens_focus_stop_error=errors.tolist(),exposure=entries[0]['exposure'])


def validate(folder,frames):
    config = read(folder/'camera.json')
    base = read(BOARD/'camera.json')
    for label in ('inputs','sources'):
        for key,digest in config[label].items():
            assert sha(ROOT/key)==digest,key
    for key in config.keys()-{'inputs','sources'}:
        assert config[key]==base[key],key
    for name in ('gloves','plss','scree','surface','handles','track','contact','details','clearance'):
        assert sha(folder/(name+'.json'))==sha(BOARD/(name+'.json')),name
    identity = sha(folder/'camera.json')
    audit = []
    identities = set()
    for f in frames:
        name = f'{f:04}.png'
        old,prior = view(BOARD/'frames'/name)
        new,rec = view(folder/'frames'/name)
        assert rec['identity']==identity and rec['frame']==f and rec['G']==2280+f
        assert rec['linear']['npz']==sha(folder/'frames'/f'{f:04}.npz')
        assert rec['body']==prior['body'] and rec['optics']==prior['optics'],f
        assert rec['sha256'] not in identities
        identities.add(rec['sha256'])
        for key in ('shutter_frames','shutter_position','exposure_ev','view_transform',
                    'look','sensor_mm','sensor_fit','fps','pixel_aspect','clip_m','global_time_s'):
            assert rec['camera'][key]==prior['camera'][key],(f,key)
        mae = float(cv2.absdiff(new,old).mean())
        if f<FIRST or f>LAST:
            assert rec['camera']==prior['camera'] and mae<.2,(f,mae)
        audit.append(dict(frame=f,sha=rec['sha256'],raw_mae=mae,
                          a=gold(old,prior),c=gold(new,rec)))
    return audit


def boards(folder,dest):
    for i,frames in enumerate(PANELS,1):
        rows = []
        for f in frames:
            pair = []
            for src,label in ((BOARD,'A'),(folder,'C')):
                pic = cv2.imread(str(src/'frames'/f'{f:04}.png'))
                tile = cv2.resize(pic,(544,306),interpolation=cv2.INTER_AREA)
                stamp(tile,f'{label}  F{f:03}',11,23)
                pair.append(tile)
            rows.append(np.hstack(pair))
        assert cv2.imwrite(str(dest/f'angle{i}.jpg'),np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,96])


def main(take,plan_only,trial):
    assert take.startswith('Traverse') and take.isidentifier()
    folder = ASSETS/'scene06'/take
    dest = folder/'qc'
    dest.mkdir(exist_ok=True,parents=True)
    t,c,plan = design(dest)
    if plan_only:
        return
    shot = np.asarray(read(folder/'rail.json')['samples'])
    assert np.array_equal(t,shot[:,0])
    assert np.max(np.abs(c-shot[:,1:]))<1.e-10
    geometry = coverage(folder,t,c)
    frames = sorted(int(p.stem)for p in (folder/'frames').glob('*.json'))
    if not trial:
        assert set(range(FIRST,LAST+1)).issubset(frames)
    audit = validate(folder,frames)
    boards(folder,dest)
    report = dict(changed=plan['changed'],trial=trial,coverage=geometry,records=audit)
    if not trial:
        report['emblem'] = {k:summary([r[k]for r in audit]) for k in ('a','c')}
    write(dest/'review.json',report)
    print('VERIFIED',take,len(audit),'frames',geometry)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('take')
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--trial',action='store_true')
    args = parser.parse_args()
    main(args.take,args.plan,args.trial)
