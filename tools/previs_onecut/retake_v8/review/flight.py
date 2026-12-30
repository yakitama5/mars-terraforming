"""撮影時刻と上映時刻を混同しない。飛行士、旗、ヘルメットの反射と探査船の軌道を測る。"""
from pathlib import Path
import json
import sys

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock8 import HEAD, EVENTS, OUT, BASE, OLD, V7, EARLY, EXTRA
from orbit import signal8
sys.path.insert(0,str(BASE/'retake_v7/lunar'))
import quality as qa
import sequence_metrics as sm
from sky_layers import cloud_flow, cloud_tint, moon_rim

EVA = OUT/'lunar/scene06/Regolith01'
HULL = OUT/'orbit/Quartz01'
CABIN = OUT/'orbit/scene07/Signal01'


def read(path):
    return json.loads(path.read_text())


def bounds():
    data = read(EVA/'scope.json')
    assert data['plant']==EVENTS['planting'] and data['hand']==2476
    rows = data['samples']
    assert [r['f'] for r in rows]==[i+d for i in range(179,345) for d in (-.25,0.,.25)]
    result = dict(count=len(rows),range=[rows[0]['f'],rows[-1]['f']])
    for key in ('helmet','cloth','earth','right','left','visor'):
        boxes = np.array([r[key] for r in rows])
        assert np.all(boxes[:,0,:]>0) and np.all(boxes[:,1,:]<[1280.,720.])
        centers = boxes[1::3].mean(1)
        speed = np.linalg.norm(np.diff(centers,axis=0),axis=1)
        result[key] = dict(minimum=boxes[:,0].min(0).tolist(),maximum=boxes[:,1].max(0).tolist(),
                           step=float(max(speed)),at=int(180+np.argmax(speed)))
    for a,b,axis in [('earth','helmet',1),('helmet','cloth',0),('earth','cloth',0)]:
        gap = np.array([r[b][0][axis]-r[a][1][axis] for r in rows])
        assert min(gap)>0.
        result[a+'_'+b] = dict(margin=float(min(gap)),f=rows[np.argmin(gap)]['f'])
    margin = read(EVA/'clearance.json')['separation_mm']
    assert margin>0.
    result['ground_gap_mm'] = margin
    return result


def rail(folder):
    info = read(folder/'rail.json')
    rows = np.array(info['records'])
    scale = info['scale']
    assert info['fields']==['frame','x','y','z','focus','iris','old_focus','old_iris']
    assert np.all(np.diff(rows[:,0])==.125)
    offset = np.linalg.norm(rows[:,1:4],axis=1)/scale
    change = (rows[:,4]-rows[:,6])/scale
    assert np.all(rows[:,4:]>0) and np.all(offset[[0,-1]]==0.)
    assert np.allclose(rows[[0,-1],4:6],rows[[0,-1],6:])
    return dict(span=rows[[0,-1],0].tolist(),samples=len(rows),scale=scale,
                peak_m=float(offset.max()),at=float(rows[offset.argmax(),0]),
                pull_m=float(change.min()),f_number=float(rows[:,5].min()),
                f_number_initial=float(rows[rows[:,5].argmin(),7]))


def plates(home,a,b):
    rows = [read(home/f'frames/{f:04}.json') for f in range(a,b+1)]
    assert [r['frame'] for r in rows]==list(range(a,b+1))
    assert len({r['sha256'] for r in rows})==len(rows)
    return rows


def geometry():
    contacts = read(EVA/'contact.json')
    assert contacts['first_frame']==94 and abs(contacts['first_contact']-94.)<1e-5
    assert contacts['open_gap_mm']>0 and contacts['close_gap_mm']<0
    gloves = read(EVA/'gloves.json')['summary']
    assert all(r['overlap_max']==0 and 0<r['min_mm']<=r['max_mm']<.5 for r in gloves.values())
    assert all(r['after_mm']<.001 for r in read(EVA/'details.json')['emblem']['modes'])
    trace = read(EVA/'rail.json')
    control = np.array(trace['samples'])
    t = control[:,0]
    original = np.array(read(sm.BOARD/'rail.json')['samples'])
    assert np.all(np.diff(t)==.125)
    assert np.array_equal(control[t>=343.75],original[t>=343.75])
    assert not any(trace['end_delta'].values())
    assert read(EVA/'handles.json')['post']['rates']==read(qa.NEXT/'entry.json')['rates']
    assert qa.sha(EVA/'plss.json')==qa.sha(qa.NEXT/'plss.json')
    stop = control[(t>=87.5)&(t<=94.25),1:7]
    assert np.all(stop==stop[0])
    target = control[(t>=.75)&(t<=94.25)]
    shift = 1.e3*np.linalg.norm(target[0,1:4]-target[-1,1:4])
    assert abs(shift-6.25)<.00001 and not np.any(np.ptp(target[:,4:7],axis=0))
    return dict(contact_gap_mm=[contacts['open_gap_mm'],contacts['close_gap_mm']],gloves=gloves,
                rail_travel_mm=float(shift),end_delta=trace['end_delta']),control


def lunar():
    rows = plates(EVA,6,343)
    assert all(r['variant']=='main' and r['samples']==36 for r in rows)
    # 旧セットの内部時刻は引き継ぐ。上映 G は章の開始位置から別に求める。
    assert all(r['G']==2280+r['frame'] and r['camera']['shutter_frames']==.5 for r in rows)
    assert all(r['body']['press']==0. for r in rows if r['frame']<=94)
    assert all(max(sum(r['body']['dust']['count'],[]))==0 for r in rows if r['frame']<=94)
    pressure = [r['body']['press'] for r in rows if 94<=r['frame']<=100]
    assert min(np.diff(pressure))>0. and abs(pressure[-1]-.49)<.0001
    pushing = [[HEAD[5]+r['frame'], round(r['body']['press'],5),
                sum(v[0] for v in r['body']['dust']['count'])]
               for r in rows if 123<=r['frame']<=144]
    assert pushing[0][1]==.49 and pushing[-1][1]==1.
    assert all(a[1]<b[1] for a,b in zip(pushing,pushing[1:]))
    assert pushing[3][2]>pushing[2][2] and pushing[7][2]>pushing[3][2]
    dust = next(r['frame'] for r in rows if max(sum(r['body']['dust']['count'],[]))>0)
    assert dust>94
    positions = np.array([r['camera']['position_m'] for r in rows if r['frame']<=88])
    step = np.linalg.norm(np.diff(positions,axis=0),axis=1)
    # 月面のセットは実寸の14.5倍。煙に隠れた先頭5コマは集計しない。
    travel = float(np.sum(step)*1000./14.5)
    assert 6.2<travel<6.26
    checks,control = geometry()
    errors = [sm.optical(control[control[:,0].searchsorted(r['frame']),1:],r['camera']) for r in rows]
    return dict(count=len(rows),press=pressure,first_dust=HEAD[5]+dust,second_press_G_depth_dust=pushing,
                checks=checks,projection_error=np.max(errors,axis=0).tolist(),
                macro_mm=travel,field=bounds())


def lunar_images(directory,v):
    # 撮影票上の金刺繍を最終MP4の同じ位置へ投影する。旗の自由端は除く。
    dark,gold,tip,grain = [],{},[],[]
    support = np.asarray(read(EVA/'contact.json')['support'][1:4])
    for f in range(6,361):
        if v==8 and f<344:
            home = EVA
        else:
            name = ('Slide01' if f<=87 else 'Retreat02' if 97<=f<=178 else
                    'Traverse01' if 180<=f<=343 else 'Landing01')
            home = qa.ASSETS/'scene06'/name
        rec = read(home/f'frames/{f:04}.json')
        assert rec['frame']==f
        g = (2280 if v==7 else HEAD[5])+f
        image = qa.rgb(directory/f'decoded/{g:04}.png')
        if 29<=f<=123:
            dark.append([f,qa.cast(image)])
        if f in (35,48,62,82,90):
            grain.append([f,*qa.local_grain(image)])
        if 87<=f<=96:
            tip.append([f,*qa.tip(rec,support)])
        if gold or (f>=122 and sm.ready(rec)):
            gold[f] = qa.gold(image,rec)
    assert min(np.diff(np.array(tip)[:,2]))>0.
    assert max(a for f,a in dark if f<=94)<.001
    entry = [min(f for f,a in dark if a>level) for level in (.001,.004)]
    # 採用した Retreat02 の進入時刻。旧固定カメラ用の閾値とは別に照合する。
    assert entry==[114,115],(v,entry)
    return dict(first_shadow=entry,tip=tip,grain=grain,**sm.emblem(gold))


def orbit():
    outgoing = rail(HULL/'outbound')
    incoming = rail(HULL/'orbital')
    assert incoming==rail(HULL/'aurora30D')
    assert .58<outgoing['peak_m']<.60 and .46<incoming['peak_m']<.47
    records = plates(CABIN,73,184)
    lamps = []
    for r in records:
        f = r['frame']
        v = r['state']['signal']
        assert v['G']==HEAD[6]+f
        assert v['lights']==signal8.levels(f)
        assert v['aperture_ratio']==signal8.stops(f) and v['coat']==signal8.gain(f)
        lamps.append(dict(G=v['G'],panel=v['lights']['panel'],response=v['lights']['Pilot | guidance return']))
    for a,b in [(115,119),(167,170)]:
        seq = lamps[a-73:b-72]
        for key in ('panel','response'):
            assert all(row[key]>seq[0][key] for row in seq[1:])
    return dict(outgoing=outgoing,incoming=incoming,lamps=lamps)


def hull(prior,current):
    # 画面全体の煙量とは別に、上部中央の外板が見えなくなる時刻を測る。
    # 両版で同じ矩形。段差と取付材の細部は圧縮後の原寸で調べる。
    x,y,w,h = 545,25,185,195
    roi = np.s_[y:y+h,x:x+w]
    results = dict(xywh=[x,y,w,h])
    for v,root,delay in [('V7',prior,0),('V8',current,EXTRA)]:
        readings = []
        for p in range(420+delay,444+delay):
            g = p+1834-(EARLY if v=='V8' else 0)
            source = V7/f'vapour/Key05/{p-99:04}.npy' if v=='V7' else OUT/f'steam/Break06/{g:04}.npy'
            alpha = np.load(source,mmap_mode='r')[roi][:,:,3]
            image = qa.rgb(root/f'{g:04}.png')
            luma = image.astype('f') @ np.asarray([.2126,.7152,.0722],'f')
            band = cv2.GaussianBlur(luma,(0,0),.9)-cv2.GaussianBlur(luma,(0,0),3.6)
            readings.append(dict(p=p,G=g,opacity=float(alpha.mean()),rms=float(np.mean(band[roi]**2)**.5),
                                 left=float(alpha[:,:55].mean()),right=float(alpha[:,-55:].mean())))
        start = float(np.median([r['rms'] for r in readings[:6]]))
        assert start>10. and max(r['opacity'] for r in readings[:6])<.01
        assert min(r['opacity'] for r in readings[-4:])>.99
        assert max(r['rms'] for r in readings[-4:])<.1*start
        # 以後に閾値を超えるコマがあれば、まだ見え隠れしているものとする。
        last = [max(r['p'] for r in readings if r['rms']>=start*t) for t in (.5,.25,.1)]
        half = next(r['p'] for r in readings if r['opacity']>=.5)
        results[v] = dict(half=half,baseline=start,last=last,series=readings)
    results['delay'] = [b-a for a,b in zip(results['V7']['last'],results['V8']['last'])]
    assert abs(results['V8']['half']-results['V7']['half']-EXTRA)<=2
    assert all(abs(n-EXTRA)<=3 for n in results['delay'])
    # 機体の幅を一度に薄く覆わない。右縁が先に隠れてから左縁に達する。
    trail = [r for r in results['V8']['series'] if 2246<=r['G']<=2255]
    assert max(r['right']-r['left'] for r in trail)>.6
    # 入り始めの左側は煙がまだ届かず0のまま。右端は一度に30%以上隠さない。
    assert all(np.min(np.diff([r[k] for r in trail]))>=0 for k in ('left','right'))
    assert max(np.diff([r['right'] for r in trail]))<.30
    assert [next(r['G'] for r in trail if r[k]>.5) for k in ('right','left')]==[2250,2253]
    return results


def drift(directory,start,stop):
    # 角の少ない蒸気は特徴点だけで速度を測れない。粒子の細かい明滅を
    # 平滑化してから、各区画で濃淡の模様が次のコマのどこへ移ったかを拾う。
    def image_at(g):
        frame = cv2.imread(str(directory/f'{g:04}.png'),cv2.IMREAD_GRAYSCALE)
        assert frame.shape==(720,1280)
        return cv2.GaussianBlur(frame.astype('f'),(0,0),3.)

    patch,reach = 64,40
    prev = image_at(start)
    series = []
    for g in range(start+1,stop+1):
        curr = image_at(g)
        hits = []
        for y in (124,360,596):
            for x in (160,480,800,1120):
                k = patch+reach
                sample = prev[y-patch:y+patch,x-patch:x+patch]
                field = curr[y-k:y+k,x-k:x+k]
                corr = cv2.matchTemplate(field,sample,cv2.TM_CCOEFF_NORMED)
                _,score,_,(u,v) = cv2.minMaxLoc(corr)
                dx,dy = u-reach,v-reach
                # 探索端まで移動したり、相関が低い区画は採用しない。
                if score>=.8 and max(abs(dx),abs(dy))<reach:
                    hits.append([dx,dy,score,score-float(corr[reach,reach])])
        assert len(hits)>=3,(g,len(hits))
        dx,dy,rho,margin = np.median(hits,axis=0).round(4).tolist()
        length = float(np.median(np.linalg.norm(np.array(hits)[:,:2],axis=1)))
        series.append(dict(G=g,count=len(hits),dx=dx,dy=dy,correlation=rho,
                           above_stationary=margin,pixels=round(length,2)))
        prev = curr
    return series


def steam_motion(prior,current):
    rows = dict(V7=drift(prior,2278,2285),V8=drift(current,2248,2273))
    for key,first in (('V7',2278),('V8',2262)):
        crossings = [r for r in rows[key] if first<r['G']<=first+7]
        assert len(crossings)==7 and all(r['count']>=8 and r['dy']<0 and
                                         r['above_stationary']>0 for r in crossings)
    return rows


def incoming_light(current):
    # 立ち上がる波の陰が一度だけ明るく戻った帯を、全景と同じ時計で追う。
    readings = []
    for g in range(2233,2246):
        gray = cv2.imread(str(current/f'{g:04}.png'),cv2.IMREAD_GRAYSCALE)
        readings.append([g,float(gray.mean()),float(gray[505:700,1180:1280].mean())])
    values = np.array(readings)[:,1:]
    spread = np.max(np.abs(np.diff(values,n=2,axis=0)),axis=0)*.5
    assert spread[0]<1.5 and spread[1]<12.
    return dict(xywh=[1180,505,100,195],G_frame_corner=readings,residual=spread.tolist())


def steam_color(current):
    # 4:2:0 の圧縮も含めた内部の色差と、晴れ際に砂の上に残る青いむらを区別する。
    rows = []
    for g in range(2254,2294):
        rgb = qa.rgb(current/f'{g:04}.png').astype('f')
        delta = rgb[:,:,0]-rgb[:,:,2]
        chroma = np.ptp(rgb,axis=2)
        y = rgb@np.array([.2126,.7152,.0722],'f')
        blue = float((delta<-5.).mean())
        if 2262<=g<=2269:
            assert abs(delta.mean())<.5 and delta.std()<1. and y.std()>12.
        if g>=2262:
            assert blue<.001
        rows.append(dict(G=g,red_blue=round(float(delta.mean()),4),deviation=round(float(delta.std()),4),
                         blue_fraction=blue,span99=float(np.percentile(chroma,99)),
                         luma_std=round(float(y.std()),4)))
    # 全面がほぼ隠れた後、暖色の残りが一度に抜けないかを圧縮後に確かめる。
    red = [s['red_blue'] for s in rows if 2254<=s['G']<=2262]
    assert max(abs(np.diff(red)))<1.8 and red[0]>3. and abs(red[-1])<.5
    return rows


def reflected(prior,current):
    # 操作音の前後で、バイザー右下に映る計器を含む同じ矩形を測る。
    # Y' は復号した RGB から計算する表示階調。ランプの放射量と区別する。
    x,y,w,h = 735,480,178,130
    levels = [95,97.5,99.5]
    pairs = []
    for g in range(2737,2746):
        row = dict(G=g,V7_G=g+16)
        for name,source,n in (('V7',prior,g+16),('V8',current,g)):
            rgb = qa.rgb(source/f'{n:04}.png')[y:y+h,x:x+w]
            luma = rgb @ np.asarray([.2126,.7152,.0722])
            row[name] = np.percentile(luma,levels).round(2).tolist()
        pairs.append(row)
    return dict(xywh=[x,y,w,h],percentiles=levels,Y709=pairs)


if __name__=='__main__':
    folder = OUT/'review'/sys.argv[1]
    assert sys.argv[1].isidentifier()
    folder.mkdir(exist_ok=True,parents=True)
    src = OUT/'prints'/sys.argv[1]
    data = dict(lunar=lunar(),orbit=orbit(),prior=lunar_images(OLD,7),current=lunar_images(src,8),
                cloud_flow=dict(V7=cloud_flow(OLD/'decoded'),V8=cloud_flow(src/'decoded')),
                cloud_tint=cloud_tint(OLD/'decoded',src/'decoded'),
                moon_rim=moon_rim(src),
                steam_motion=steam_motion(OLD/'decoded',src/'decoded'),
                steam_color=steam_color(src/'decoded'),
                incoming_light=incoming_light(src/'decoded'),
                reflected=reflected(OLD/'decoded',src/'decoded'),
                hull=hull(OLD/'decoded',src/'decoded'))
    (folder/'flight.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print('撮影範囲',data['lunar']['count'],data['lunar']['first_dust'],data['lunar']['macro_mm'])
    print('移動量',data['orbit']['outgoing']['peak_m'],data['orbit']['incoming']['peak_m'])
    print('外板の細部が見える時間の差',data['hull']['delay'])
