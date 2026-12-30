"""遮蔽の時刻と床を走る先端、完全遮蔽時の寄与、露光中の実際の位置を検査する。"""
from pathlib import Path
import sys

import cv2
import numpy as np

from steam import tl,show,FLIGHT,RISE,COVER,INSIDE,V7,OUT,recipe
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'finish'))
from pad import BANK,steam,project,DOLLY,STRIKE,stage
import arc8


def wave():
    rows = list(steam().values())
    v7 = [tl.read(p) for p in sorted((V7/'vapour/Key05').glob('0*.json'))]
    assert tl.read(BANK/'summary.json')['recipe']==recipe()
    thresholds = []
    for t in (.5,.9,.99,.999):
        a,b = [next(r for r in source if r['mean']>=t) for source in (v7,rows)]
        old = a['F']+99
        delta = b['p']-old
        assert 29<=delta<=31
        thresholds.append(dict(threshold=t,old=a['G'],old_p=old,new=b['G'],p=b['p'],delay=delta))
    lanes = []
    for j,(left,right) in enumerate(((.09,.25),(.42,.58),(.75,.91))):
        onset = next(r for r in rows if r['lanes'][j])
        end = next(r for r in rows if r['lanes'][j] and r['lanes'][j][1]==719)
        assert onset['floor']<.15 and onset['lanes'][j][1]<610
        line = []
        for g in range(onset['G'],end['G']+1):
            layer = np.load(BANK/f'{g:04}.npy',mmap_mode='r')
            values = np.mean(layer[:,int(1280*left):int(1280*right),3],1)
            y = np.flatnonzero(values>.35)
            bounds = steam()[g]['lanes'][j]
            assert (int(y[0]),int(y[-1]))==tuple(bounds)
            line.append([g,*bounds])
        step = np.diff([v[-1] for v in line])
        assert 0<step.min()<=step.max()<=12 and len(line)>=16
        lanes.append(dict(x=[left,right],first=line[0],edge=line[-1],track=line,
                          min=int(step.min()),max=int(step.max())))
    # 接近した右の波頭。手前の低い層から連続して立ち、空まで遮る。
    # 右側の構造物を含まない縦帯で、途中に透けた隙間が生まれないことも検査。
    rising = []
    for p in range(445,458):
        g = p+show.HEAD[4]-show.OFFSET
        a = np.load(BANK/f'{g:04}.npy',mmap_mode='r')[:,1075:1229,3].mean(axis=1)
        covered = np.flatnonzero(a>.4)
        assert covered.size and len(covered)==720-covered[0]
        rising.append([g,int(covered[0])])
    steps = -np.diff([r[1] for r in rising])
    assert rising[0][1]>500 and rising[-1][1]==0 and 0<min(steps)<=max(steps)<100
    pure = []
    for g in range(COVER,INSIDE+1):
        image,info = project(g)
        assert info['pure'] and 'input' not in info and steam()[g]['minimum']>.998
        # 内部は散乱光の明暗だけ。シャッターが入口にまたがる1階調の差まで許す。
        b,green,r = cv2.split(image.astype('i2'))
        gap = int(np.ptp(image,axis=2).max())
        assert gap<=1 and int(r.max())<240 and image.std()>12.
        pure.append(dict(G=g,minimum=steam()[g]['minimum'],mean=float(image.mean()),
                          deviation=float(image.std()),channel_span=gap,
                          red_max=int(r.max()),warm_max=int((r-b).max())))
    assert len(pure)==8
    return dict(thresholds=thresholds,lanes=lanes,rising_right=rising,pure=pure)


def ascent():
    entries = []
    for p in range(443,474):
        folder = FLIGHT if p==443 else RISE
        src = folder/f'frames/{p:04}.png'
        row = tl.read(src.with_suffix('.json'))
        log = tl.read(folder/f'prints/{p-99:04}.json')
        g = p + show.HEAD[4]-show.OFFSET
        assert row['frame']==row['screening']['projected']==p
        assert tl.sha(src)==row['sha256'] and tl.sha(src.with_suffix('.json'))==log['record']
        assert row['shutter']==.5 and row['device']=='GPU' and row['gpu_oidn']
        z = row['vfx']['evaluated'][2]
        assert abs(z-row['sim'][0])<.00001 and row['sim']==log['sim']
        assert log['scatter']==0. and log['atmosphere']['embers']['count']==0
        assert log['atmosphere']['peak_jet']==0.
        entries.append(dict(p=p,G=g,z=z,height=row['sim'][0],velocity=row['sim'][1],ice=log['ice'],
                      elevation=steam()[g]['elevation'],raw=row['sha256'],print=log['sha256']))
    for key in ('raw','print','height','z'):
        assert len(set(r[key] for r in entries))==31
    for key in ('z','velocity','elevation'):
        assert np.min(np.diff([r[key] for r in entries]))>0.
    assert entries[0]['elevation']>10. and entries[-1]['G']==COVER-1
    return entries


def prior_approach():
    """旧版は周回の終わりだけ V6 の撮影票。上映コマから原板をたどって照合する。"""
    rows = []
    for f in range(1,96):
        g = show.HEAD[4]+f
        if f<=81:
            log = tl.read(V7/f'changed/Jetty01/log/{g:04}.json')
            path = show.BASE/log['raw']
            expected = log['record']
        else:
            note = tl.read(V7/f'splices/Cut02/log/{g:04}.json')
            log = tl.read(show.V6/f'C/01/log/{g:04}.json')
            assert note['raw']==log['input_hash'] and note['source']==log['source']
            path = show.BASE/log['input']
            expected = log['receipt']
        path = path.with_suffix('.json')
        assert tl.sha(path)==expected
        camera = tl.read(path)['camera']
        assert camera['frame']==f and camera['shift']==[0.,0.] and camera['sensor_mm']==arc8.SENSOR
        m = np.array(camera['camera_world'])
        lens = camera['lens_mm']*1280./arc8.SENSOR
        rows.append(dict(G=g,F=f,record=expected,horizon=float(360.-lens*m[2,2]/m[2,1]),
                         lens_px=lens,yaw_deg=float(np.degrees(np.arctan2(m[0,2],-m[1,2])))))
    sky_motion(rows)
    return rows


def sky_motion(motion):
    angles = np.unwrap(np.radians([r['yaw_deg'] for r in motion]))
    lens = np.array([r['lens_px'] for r in motion])
    h = np.array([r['horizon'] for r in motion])
    speed = np.hypot(np.diff(h),np.diff(angles)*.5*(lens[1:]+lens[:-1]))
    for row,value in zip(motion[1:],speed,strict=True):
        row['sky_px'] = float(value)
    return speed


def approach():
    # 機構の時計と別に、露光したカメラから水平線と機体の上下端を測り直す。
    spec = tl.read(DOLLY/'v8.json')
    home = Path(__file__).resolve().parent
    for key,file in [('program',home/'approach.py'),('track',home/'arc8.py'),
                     ('clock',home.parent/'clock8.py'),('shell',home.parent/'workshop/lift8.py')]:
        assert spec[key]==tl.sha(file)
    arc = spec['arc']
    foot = np.array(arc['foot'])
    goals = {r['F']:r['targets'] for r in arc['samples']}
    assert len(goals)==244
    for f in (1,arc8.END):
        goals[f] = arc['guards'][str(f)]
    motion = []
    measures = []
    for f in range(1,50):
        src = DOLLY/f'frames/{f:04}.json'
        d = tl.read(src)
        q = show.approach(f)
        stamp = d['cut8']
        assert stamp==dict(F=f,G=1933+f,mechanical=round(q),projected=q,
                           open=show.approach(f-.25),close=show.approach(f+.25))
        assert d['frame']==d['camera']['frame']==round(q) and d['shutter']==.5
        assert d['device']=='GPU' and d['gpu_oidn'] and d['camera']['dof_enabled']
        assert d['sha256']==tl.sha(src.with_suffix('.png'))
        assert d['source']==tl.sha(DOLLY/'v8.json') and abs(d['quay']['K']-636.-q)<1.e-6
        cam = d['camera']
        assert cam['shift']==[0.,0.] and cam['sensor_mm']==arc8.SENSOR
        assert abs(cam['projection'][0][0]*640.-cam['lens_mm']*1280./arc8.SENSOR)<.001
        row = arc8.gauge(cam,foot,d['quay']['scale'])
        measures.append(row)
        if f in goals:
            # 机上の模型はミリ単位。実寸の測定用に割り戻す際にごく小さな誤差が出る。
            assert np.all(np.abs(row-goals[f])<[.002,.002,.00001,.01,.01,.08,.002,.00001]),f
        v = d['vfx']
        motion.append(dict(**stamp,width=stamp['close']-stamp['open'],pressure=v['pressure'],
                           drops=v['spray'].get('primary',{}).get('count',0),sha=d['sha256']))
        motion[-1].update(horizon=float(row[0]),height_px=float(row[5]),top_px=float(row[4]-row[5]),
                          lens_px=float(row[1]),yaw_deg=float(np.degrees(row[7])))
    base,size = np.array(measures).T[4:6]
    speed = sky_motion(motion)
    # 途中の失速と縮小を許さない。散水への接続部は一度だけ滑らかに速度を落とす。
    peak = int(np.argmax(speed))
    assert peak>=arc8.END-1 and np.all(np.diff(speed[:peak+1])>0.)
    assert np.all(np.diff(speed[peak:])<0.) and np.max(abs(np.diff(speed)))<5.
    assert np.min(np.diff(size))>0. and np.max(np.diff((base-size)[:arc8.END]))<0.
    assert len(set(r['sha'] for r in motion))==49
    start = next(r for r in motion if r['pressure']>0.)
    effect, = [r for r in tl.read(OUT/'sound/placements.json') if r['event']['label']=='放水の噴射']
    assert start['G']==next(r['G'] for r in motion if r['drops'])==effect['event']['frame']==1967
    assert effect['start_sample']==show.sample(start['G'])
    assert min(np.diff([r['projected'] for r in motion]))>=1.
    return motion


def wire():
    # 外板が被らない最初の3コマだけは、前章と同じ線材の中心を直接照合できる。
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'workshop'))
    import tube8
    result = []
    for g in range(1934,1937):
        row = tl.read(DOLLY/f'frames/{g-1933:04}.json')
        points,_ = tube8.locations(g,row)
        image,_ = project(g)
        levels = tube8.heights(image,points)
        assert levels['rings']>45. and levels['rods']>45.
        result.append(dict(G=g,**levels))
    return result


def ignition():
    rows = []
    signature = tl.read(STRIKE/'negative.json')
    assert signature['flash']==tl.sha(Path(__file__).with_name('contact.py'))
    assert signature['ignition']==show.IGNITION
    for p in range(218,225):
        bank = stage(p)
        d = tl.read(bank/f'frames/{p:04}.json')
        lights = d['screening']['pressure']
        lamps = lights['flux']
        g = p + show.HEAD[4]-show.OFFSET
        assert not any(lamps[1:])
        image,info = project(g)
        assert info['take']==bank.name
        zone = image[380:560,425:750,::-1].astype('f')
        y = zone @ np.array([.2126,.7152,.0722],'f')
        rows.append(dict(G=g,p=p,flux=lamps[0],sample=show.sample(g),pressure=lights['pressure'],
                         mean_Y=float(y.mean()),red_blue=float((zone[:,:,0]-zone[:,:,2]).mean()),
                         over252=int((y>=252.).sum())))
    first = rows[1]
    assert rows[0]['flux']==first['pressure']==0. and first['flux']>4000.
    assert first['mean_Y']-rows[0]['mean_Y']>25. and first['red_blue']-rows[0]['red_blue']>25.
    assert all(a['mean_Y']>b['mean_Y'] for a,b in zip(rows[1:],rows[2:]))
    assert not any(r['over252'] for r in rows)
    assert rows[1]['G']==show.IGNITION and rows[1]['sample']==3209600
    return rows


if __name__=='__main__':
    result = wave()
    print('WAVE',result['thresholds'],flush=True)
    result['ascent'] = ascent()
    result['prior_approach'] = prior_approach()
    result['approach'] = approach()
    result['wire'] = wire()
    result['ignition'] = ignition()
    tl.dump(OUT/'pad/proof.json',result)
    print('RISE',len(result['ascent'])-1,result['ascent'][-1]['z'])
