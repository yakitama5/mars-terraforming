"""実レンズと遮蔽物で発射を再計測。原画番号と上映時刻の混同、二重の発光を検出する。"""
import argparse
from pathlib import Path
import sys
import numpy as np
import cv2

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/'finish')]
import edit
from edit import tl,clk,OUT,OLD,HEAD,SMOKE
from plume27 import volume
from depth26.solids import depth
from ignition26 import brine,countdown
from frost import Shards
import ascent
cv2.setNumThreads(1)


def frame(p):
    return tl.read(OLD/f'scene05/masterV6_01/frames/{p:04}.json')


def measure(ice,p,row,more):
    xyz,vel,radius,_=ice.flight(p)
    c=volume.coordinates(row,1280,720)
    eye=xyz-c[:3]
    screen=eye@c[3:12].reshape(3,3).T
    z=screen[:,2]
    px=c[12]/np.maximum(z,.035)
    xy=screen[:,:2]*px[:,None]+c[14:]
    r=radius[:,0]*px
    x,y=np.floor(xy).astype(int).T
    valid=(z>.035)&(x>=0)&(x<1280)&(y>=0)&(y<720)&(r>0.)
    total=int(valid.sum())
    a=np.where(valid)[0]
    z_buffer=depth(row,1280,720,more)
    # 基準となる構造物より手前。水蒸気による部分的な遮蔽はこの計数に含めない。
    area=a[z[a]<z_buffer[y[a],x[a]]]
    shown=area[r[area]>1.5]
    dropping=vel[shown,2]<0.
    return dict(active=int(np.count_nonzero(radius)),frustum=total,front=int(len(area)),
                large=int((r[area]>3.).sum()),readable=int(len(shown)),descending=int(dropping.sum()),
                radius_max=float(r[area].max(initial=0.)),top=int((y[shown]<210).sum()))


def pose(row):
    c=volume.coordinates(row,1280,720)
    return dict(radius_m=float(np.hypot(*c[:2])),
                elevation=float(np.degrees(np.arcsin(c[11]))),
                focus=row['camera']['focus_m'],lens=row['camera']['lens_mm'])


def assess(name,brief=False):
    assert name.isidentifier()
    folder=OUT/'pad'/name
    dolly=tl.read(folder/'dolly.json')
    more=np.load(folder/'manifolds.npy',mmap_mode='r')
    ice=Shards()
    frames=sorted(int(x.stem) for x in (folder/'frames').glob('*.json'))
    if not brief:
        assert frames==list(range(195,444)),(len(frames),frames[-4:])
        assert dolly['show_clock']['events']==clk.EVENTS
    assert max(dolly['interpolation_error'].values())<.0001
    assert dolly['physical_offset']==clk.OFFSET
    assert max(q['max_error'] for q in dolly['umbilicals'])<.0001
    records=[]
    for p in frames:
        f=p-clk.OFFSET
        record=tl.read(folder/f'frames/{p:04}.json')
        data=tl.read(folder/f'prints/{f:04}.json')
        assert tl.sha(folder/f'prints/{f:04}.png')==data['sha256']
        assert data['input_sha']==record['sha256'] and data['p']==p
        assert data['G']==f+HEAD[4] and data['camera']==clk.camera(f-clk.DELAY)
        assert record['screening']['G']==data['G'] and record['screening']['frame']==f
        assert data['sim'][0]==record['sim'][0] and abs(record['sim'][0]-ascent.height(p))<.0001
        assert record['camera']['shutter_frames']==.5
        assert abs(data['thrust']-countdown.thrust(f-clk.DELAY))<1.e-6
        if not brief:
            assert data['ice']==int(np.count_nonzero(ice.flight(p)[2])),p
        if f>=SMOKE[0]:
            assert data['atmosphere']['embers']['count']==0 and data['scatter']==0.
        if f<=120 or f>=236:
            original=frame(f if f<=120 else p)
            for key in ('camera_world','lens_mm','fstop','focus_m','exposure_ev'):
                assert np.max(np.abs(np.subtract(record['camera'][key],original['camera'][key])))<.00018
        r=dict(G=data['G'],F=f,p=p,a=data['a'],altitude=record['sim'][0],
               ice=data['ice'],pressure=data['thrust'],camera_frame=data['camera'],**pose(record))
        if p in (369,377,387,397,400,407,414,421,432):
            r['projection']=measure(ice,p,record,more)
        records.append(r)
    baseline=tl.read(OLD/'scene05/launch26WYZB/frames/0432.json')
    ref=np.load(OLD/'scene05/launch26WYZB/manifolds.npy',mmap_mode='r')
    previous=measure(brine.Ice(),432,baseline,ref)
    peak=next(a for a in records if a['G']==2221)['projection']
    if not brief:
        assert previous['frustum']==4 and peak['readable']>=100 and peak['large']>30
        assert peak['descending']>peak['readable']*.8
        assert all(x['elevation']<19. and x['radius_m']>25. for x in records if x['F']>=246)
        assert all(a['camera_frame']<b['camera_frame'] for a,b in zip(records,records[1:]))
        assert [a['G'] for a in records if a['pressure']>0.][0]==clk.EVENTS['ignition']+1
        assert [a['G'] for a in records if a['pressure']==1.][0]==clk.EVENTS['full']
        assert [a['G'] for a in records if a['altitude']>0.][0]==clk.EVENTS['release']+1
    shots=[pose(frame(p)) for p in range(345,447)]
    canopy=[tl.read(OUT/'vapour'/edit.FOG/f'{t:04}.json') for t in range(SMOKE[0]+1,SMOKE[-1])]
    assert len(canopy)==70 and all(0.<=s['minimum']<=s['maximum']<=1. for s in canopy)
    full=[r for r in canopy if SMOKE[1]<=r['F']<=SMOKE[2]]
    assert len(full)==8 and min(r['minimum'] for r in full)>.998
    lo,hi=min(q['elevation'] for q in shots),max(q['elevation'] for q in shots)
    result=dict(preview=brief,previous=previous,new=peak,range_deg=[lo,hi],
        previous_high_deg=max(pose(frame(p))['elevation']for p in range(345,748)),
        max_rotation_deg_s=dolly['peak_angular_deg_s'],min_radius_m=min(s['radius_m'] for s in shots),
        secondary_light_stopped=HEAD[4]+SMOKE[0],smoke_only=[s['G'] for s in full],
        min_opacity=min(s['minimum'] for s in full),rendered=len(records))
    print(result,flush=True)
    tl.dump(folder/'audit.json',dict(result,frames=records))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('name',nargs='?',default=edit.FLIGHT)
    cli.add_argument('--brief',action='store_true')
    assess(**vars(cli.parse_args()))
