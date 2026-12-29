"""I09e。撮影時計、粒の支持点、踏面の明暗、砂の稜線と肘の折れを同一座標で照合。"""
import sys
from pathlib import Path
import numpy as np
import cv2
import deposit
from ground import read,dump,sha,topo,eject06
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
from match import signed,signature,get,card,moon,nanokit
from powder_test import compare

base=deposit.OUT
old=base/'sand04'
new=base/'sand05'
bed=base/'bed05'
flight=base/'flights05'
frames=[75,94,99,104,114,128,144,183,292,329,360]

def physical():
    deposit.choose(int(bed.name[-2:]))
    g=eject06.Ground()
    soil=read(bed/'geometry.json')
    evidence=read(flight/'evidence.json')
    assert sha(bed/'floor.npz')==soil['terrain']==evidence['ground']
    assert sha(flight/'paths.npz')==evidence['paths']
    assert sha(bed/'clumps.npy')==soil['clumps']
    with np.load(flight/'paths.npz')as p:
        born,first,second,edge=(p[k] for k in ('born','first','second','edge'))
        hit=g.clearance(p['p'],p['v'],born,first,edge)
        bounce=g.clearance(p['q'],p['rebound'],born+30*first,second,edge)
        x,y,z=p['rest'].T
        rest=z-g.f.sample(x,y,True)-edge
        err=[float(abs(v).max()*1e3) for v in (hit,bounce,rest)]
        assert max(err)<.00002
        dust={str(f):int(((born<=f)&(p['stop']>f)).sum()) for f in frames}
    reference={'bed08':'bed07','bed09':'bed08','bed10':'bed09'}.get(bed.name,'bed04')
    with np.load(base/reference/'floor.npz')as prior:
        a=prior['a']
        ix=np.searchsorted(g.f.a,a)
        assert np.array_equal(g.f.a[ix],a)
        h=g.f.z[np.ix_(ix,ix)]-prior['z']
        x,y=a[None,:],a[:,None]
        if bed.name=='bed10':
            left=(x<=-.48)&(x>=-4.5)&(y>=.26)&(y<=13.12)
            right=(x>.15)&(x<1.38)&(y>-.31)&(y<.24)
            assert np.all(h[~(left|right)]==0)
            assert np.array_equal(prior['delta'],g.f.delta)
        elif bed.name=='bed09':
            assert np.all(h[(x>-.48)|(x< -4.5)|(y<.26)|(y>13.12)]==0)
            assert np.array_equal(prior['delta'],g.f.delta)
        elif bed.name=='bed08':
            assert np.all(h[(x<.565)|(x>1.36)|(y<-.29)|(y>.036)]==0)
            assert np.array_equal(prior['delta'],g.f.delta)
        else:
            assert np.all(h[(x<.15)|(x>.54)|(y<-.06)|(y>.2)]==0)
    info=dict(error_mm=err,dust=dust,source=sha(bed/'geometry.json'),commit=nanokit.PIN)
    print(info,flush=True)
    dump(bed/'support.json',info)
    return info

def screen(data,point):
    c=data['camera']
    m=np.array(c['projection'])@np.linalg.inv(c['camera_world'])
    a=m@np.r_[14.5*np.array(point),1.]
    return np.array([640.,360.])+np.array([640.,-360.])*a[:2]/a[3]

def inspect(keys_only=False):
    checks=physical()
    chosen=[94,128,183,360] if keys_only else frames
    moon(new.name,chosen)
    compare(new.name,int(bed.name[-2:]),old.name)
    prior=new/('vs'+old.name[-1])
    prior.mkdir(exist_ok=True)
    card(prior,[('same camera',old/f'frames/{f:04}.png',new/f'frames/{f:04}.png') for f in chosen if f!=144])
    report={}
    small=[]
    surface=topo.Floor()
    xy=np.array(read(bed/'sightlines.json')['bank']['crest_mm'][:2])/1.e3
    for f in chosen:
        paths=[folder/f'frames/{f:04}.png'for folder in (old,new) if folder==new or f!=144]
        if not keys_only and f in (104,114,128):paths.append(new/f'nodust/{f:04}.png')
        images=[get(path) for path in paths]
        data=[signed(path) for path in paths]
        current=data[int(f!=144)]
        assert current['G']==2680+f
        assert all(d['camera']==current['camera'] and d['body']['press']==current['body']['press'] and d['samples']==36 for d in data)
        assert sum(a for a,b in current['body']['dust']['count'])==checks['dust'][str(f)]
        def crop(tag,x,y,w,h,scale):
            clips=[a[y:y+h,x:x+w]for a in images]
            row=np.hstack(clips)
            assert cv2.imwrite(str(new/f'qa/{tag}{f}.png'),cv2.resize(row,None,fx=scale,fy=scale,interpolation=cv2.INTER_NEAREST))
            rec[tag]=dict(box=[x,y,w,h],sigma=[float((c@[.0722,.7152,.2126]).std())for c in clips],
                     highpass=[signature(c)['micro_rms']for c in clips],
                     mae=[float(cv2.absdiff(a,b).mean())for a,b in zip(clips,clips[1:])])
        rec=dict(seconds=[d['seconds']for d in data])
        if f in (75,94):
            crop('sole',944,314,180,36,4)
        if f==128:crop('arm',637,275,150,150,3)
        if f==183 and bed.name in ('bed09','bed10'):
            crop('leftSixth',220,448,76,82,7)
            crop('leftTrail',212,452,389,190,2)
            crop('leftFirst',504,567,87,74,7)
            crop('leftSecond',361,529,88,73,7)
        if 99<=f<360:
            p=screen(current,[0.,0.,0.])
            z=float(surface.height(*xy,f))
            q=screen(current,[*xy,z])
            rec.update(base=p.tolist(),crest=q.tolist())
            w,h=(275,147)if f<=104 else (78,49)
            crop('ridge',int(p[0])-w//2,min(720-h,int(p[1])-h//2),w,h,2 if f<=104 else 6)
        small.append(np.hstack([cv2.resize(a,(240,135),interpolation=cv2.INTER_AREA) for a in [images[0],images[int(f!=144)]]]))
        report[str(f)]=rec
    assert cv2.imwrite(str(new/'qa/small.png'),np.vstack(small))
    dump(new/'qa/regions.json',report)
    print('VERIFIED',len(report),flush=True)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[-1].isdigit():
        index=int(sys.argv[-1])
        old,new,bed,flight=[base/path for path in (f'sand{index-1:02}',f'sand{index:02}',f'bed{index:02}',f'flights{index:02}')]
    if 'physical'in sys.argv:physical()
    else:inspect('keys' in sys.argv)
