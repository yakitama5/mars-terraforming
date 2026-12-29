"""引きの比較。時刻一致の板と、同じ写幅の板を分けて出す。"""
from pathlib import Path
import json
import sys
import numpy as np
import cv2
from quality import ASSETS,ROOT,read,sha,view,rgb,stamp,cast,CREW
import soil_cache
soil_cache.install()
import camera06
from topography06 import Floor, press
from retreat_rail import FIRST,LAST,path

BOARD = ASSETS/'scene06/Landing01'


def screen(camera,xyz):
    uv = camera06.project(camera[:3],camera[3:5],camera[5],xyz)
    depth = -((xyz-camera[:3])@camera06.rotation(*camera[3:5])[:,2])
    uv[depth<.005] = np.nan
    return uv


def ground(camera,terrain,t):
    # 撮像面の格子から下向きに伸ばした視線上の近景。接地点の変形は
    # 露光中央値に固定してカメラに由来する流れだけを測る。
    x,y = np.meshgrid(np.linspace(-17.35,17.35,36),np.linspace(-9.81,9.81,20))
    p = camera[:3]
    ray = np.column_stack((x.ravel(),y.ravel(),np.full(x.size,-camera[5])))
    ray = ray@camera06.rotation(*camera[3:5]).T
    ray = ray[ray[:,2] < -.15*camera[5]]
    z = 0.
    u = press(t)
    for _ in range(4):
        pos = p+(z-p[2])/ray[:,2:3]*ray
        z = ((1.-u)*terrain.sample(*pos[:,:2].T)+u*terrain.sample(*pos[:,:2].T,True))[:,None]
    pos[:,2] = z[:,0]
    return pos


def trace(camera,samples):
    a,b,c = (screen(row,xyz) for row,xyz in zip(camera,samples))
    valid = ((b>=0)&(b<[1280,720])).all(axis=1)
    lengths = np.linalg.norm(c[valid]-a[valid],axis=1)
    if len(lengths)==0:
        return None
    return np.percentile(lengths,[50,95,99,100]).tolist()


def measures(times,rows,boots,terrain):
    speed = 240*np.diff(rows[:,:3],axis=0)
    acceleration = 240*np.diff(speed,axis=0)
    rate = np.linalg.norm(np.diff(rows[:,3:5],axis=0),axis=1)*240.
    width = np.linalg.norm(rows[:,:3],axis=1)*36./rows[:,5]
    region = (times[:-1]>=94.)&(times[:-1]<179.)
    motion = []
    for f in range(96,180):
        j = np.searchsorted(times,f)
        cards = rows[[j-2,j,j+2]]
        flow = trace(cards,boots[f-96])
        dirt = ground(cards[1],terrain,f)
        field = trace(cards,[dirt]*3)
        motion.append(dict(frame=f,width=float(width[j]),shutter_boot=flow,shutter_ground=field,
                           speed=float(np.linalg.norm(speed[j]))))
    def peak(key):
        return max(row[key][2] for row in motion if row[key] is not None)
    peak_ground = peak('shutter_ground')
    result = dict(peak_speed_m_s=float(np.max(np.linalg.norm(speed[region],axis=1))),
        peak_accel_m_s2=float(np.max(np.linalg.norm(acceleration[region[:-1]],axis=1))),
        peak_angular_deg_s=float(np.degrees(rate[region].max())),
        peak_log_width_per_frame=float(np.diff(np.log(width))[region].max()*8.),
        peak_boot_p99_px=peak('shutter_boot'),peak_ground_p99_px=peak_ground,
        first_boot_in_frame=next(row['frame'] for row in motion if row['shutter_boot']),
        width_at_101_mm=1000.*motion[5]['width'])
    return result,motion


def board(directory,dest,pairs,width=480):
    panels = []
    for i,j in pairs:
        parts = []
        for folder,f,tag in ((BOARD,i,'A'),(directory,j,'B')):
            raw = cv2.imread(str(folder/'frames'/f'{f:04}.png'))
            tile = cv2.resize(raw,(width,width*9//16),interpolation=cv2.INTER_AREA)
            stamp(tile,f'{tag}   F{f:03}',10,22)
            parts.append(tile)
        panels.append(np.hstack(parts))
    assert cv2.imwrite(str(dest),np.vstack(panels),[cv2.IMWRITE_JPEG_QUALITY,95])


def validate(folder,frames):
    proof = read(folder/'camera.json')
    for label in ('inputs','sources'):
        for filename,digest in proof[label].items():
            assert sha(ROOT/filename)==digest,filename
    other = read(BOARD/'camera.json')
    for key in proof.keys()-{'inputs','sources'}:
        assert proof[key]==other[key],key
    for name in ('gloves','plss','scree','surface','handles','track','contact','details','clearance'):
        assert sha(folder/(name+'.json'))==sha(BOARD/(name+'.json')),name
    gate = sha(folder/'camera.json')
    result = []
    existing = set()
    for f in frames:
        name = f'{f:04}.png'
        old,base = view(BOARD/'frames'/name)
        new,rec = view(folder/'frames'/name)
        assert rec['identity']==gate and rec['frame']==f and rec['G']==2280+f
        assert rec['sha256'] not in existing
        existing.add(rec['sha256'])
        assert rec['linear']['npz']==sha(folder/'frames'/f'{f:04}.npz')
        assert rec['body']==base['body'] and rec['optics']==base['optics'],f
        assert rec['camera']['shutter_frames']==.5 and rec['camera']['shutter_position']=='CENTER'
        if f<=96 or f>=179:
            assert rec['camera']==base['camera'] and cv2.absdiff(new,old).mean()<.2
        if f<=101:
            assert rec['camera']['camera_world']==read(BOARD/'frames/0094.json')['camera']['camera_world']
        result.append(dict(frame=f,sha=rec['sha256'],raw_mae=float(cv2.absdiff(new,old).mean()),
                           shadow_a=cast(old),shadow_b=cast(new)))
    return result


def review(take,trial):
    assert take.startswith('Retreat') and take.isidentifier()
    folder=BOARD.parent/take
    dest=folder/'qc'
    dest.mkdir(exist_ok=True)
    base=np.array(read(BOARD/'rail.json')['samples'])
    t,a=base[:,0],base[:,1:]
    b=np.array(read(folder/'rail.json')['samples'])[:,1:]
    assert np.max(abs(b-path(t,a)))<1.e-10
    outside=(t<=96.25)|(t>=178.75)
    assert np.array_equal(a[outside],b[outside])
    diff=[f for f in range(1,361) if not np.array_equal(a[abs(t-f)<=.25],b[abs(t-f)<=.25])]
    assert diff==list(range(FIRST,LAST+1))
    projection=read(folder/'projection.json')
    assert sha(folder/'boots.npy')==projection['boot']
    boots=np.load(folder/'boots.npy')
    for j,geometry in enumerate(projection['geometry']):
        source=read(BOARD/'frames'/f'{96+j:04}.json')
        assert geometry==source['body']['geometry'][CREW]['geometry'],96+j
    terrain=Floor()
    stats_a,flow_a=measures(t,a,boots,terrain)
    stats_b,flow_b=measures(t,b,boots,terrain)
    for k in ('peak_speed_m_s','peak_accel_m_s2','peak_log_width_per_frame','peak_boot_p99_px','peak_ground_p99_px'):
        assert stats_b[k]<stats_a[k],k
    frames=sorted(int(p.stem) for p in (folder/'frames').glob('*.json'))
    audit=validate(folder,frames)
    if not trial:
        assert set(diff).issubset(frames)
    def match(f):
        width=flow_b[f-96]['width']
        return min(flow_a,key=lambda row:abs(np.log(row['width']/width)))['frame']
    same_time=[98,101,104,108,113,118,123,128,132,136,141,144,148,154,160,174]
    for first in range(0,len(same_time),4):
        selected=same_time[first:first+4]
        board(folder,dest/f'time{first//4+1}.jpg',[(f,f) for f in selected])
    width_pairs=[(match(f),f) for f in (108,118,128,136,141,148,154,160)]
    board(folder,dest/'angle1.jpg',width_pairs[:4])
    board(folder,dest/'angle2.jpg',width_pairs[4:])
    report=dict(trial=trial,changed=[FIRST,LAST],outer_identical_samples=int(outside.sum()),
                pose_samples=int(len(boots)),vertices=int(boots.shape[2]),a=stats_a,b=stats_b,
                pairs=width_pairs,records=audit)
    (dest/'review.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    (dest/'motion.json').write_text(json.dumps(dict(a=flow_a,b=flow_b),allow_nan=False))
    print('VERIFIED',take,'frames',len(frames),'A',stats_a,'B',stats_b,'widths',width_pairs)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('take')
    parser.add_argument('--trial',action='store_true')
    args=parser.parse_args()
    review(args.take,args.trial)
