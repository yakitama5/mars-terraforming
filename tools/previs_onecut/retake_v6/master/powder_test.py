"""同一機材で靴底の溝、粒影、旗周囲と離れた地面、軌道・着地を再検査。"""
from match import *
from continuity import probe6
import sys

MARKS={
    94:dict(foreground=(111,536,315,152),tread=(750,263,500,120)),
    183:dict(nearside=(700,657,154,50),far=(890,350,112,39),
          tracks=(805,617,73,31),hatch=(132,68,200,210),elbow=(591,288,120,150)),
    360:dict(sleeve=(465,430,98,222)),
}

def compare(name,bed_number,first):
    base=OUT/'scene06'
    take=base/name
    result={}
    for f,boxes in MARKS.items():
        seq=[BASE/prior()[OLD[5]+f-1]['input'],base/first/f'frames/{f:04}.png',take/f'frames/{f:04}.png']
        paths=[get(p)for p in seq]
        for k,(x,y,w,h) in boxes.items():
            crops=[b[y:y+h,x:x+w]for b in paths]
            def detail(crop):
                bgr=crop.astype('f')
                lum=bgr@np.asarray([.0722,.7152,.2126])
                return dict(mean=lum.mean(),hist=np.percentile(lum,[5,50,95]).tolist(),p90_range=float(np.ptp(np.percentile(lum,[5,95]))),
                            highpass=signature(crop)['micro_rms'],mae=float(cv2.absdiff(crop,crops[0]).mean()))
            rows=list(map(detail,crops))
            result[k]=dict(F=f,rectangle=[x,y,w,h],plates=seq,comparison=rows)
            print(k,np.round([[r['mean'],r['p90_range'],r['highpass'],r['mae']] for r in rows],2).tolist())
            strip=cv2.hconcat(crops)
            assert cv2.imwrite(str(take/f'qa/{k}.png'),cv2.resize(strip,(3*w*2,2*h),interpolation=cv2.INTER_NEAREST))
    flight=read(base/f'flights{bed_number:02}/evidence.json')
    ground=read(base/f'bed{bed_number:02}/geometry.json')
    hit=read(take/'contact.json')
    assert flight['n']==sum(c['n']for c in flight['classes'])==239340 and flight['gravity']==1.62
    assert hit['first_frame']==94 and abs(hit['first_contact']-94.)<1e-5
    assert hit['z']==ground['z']and hit['open_gap_mm']>0>hit['close_gap_mm']
    first=min(c['born']['min']for c in flight['classes'])
    last=max(c['land']['max']for c in flight['classes'])
    assert first>hit['first_contact']and last<179
    assert all(c['gravity_error']<1e-8 for c in flight['classes'])
    assert all(a==b==0 for a,b in read(take/'frames/0094.json')['body']['dust']['count'])
    assert [sum(group)for group in zip(*read(take/'frames/0183.json')['body']['dust']['count'])]==[0,flight['n']]
    motion=read(take/'orbit.json')['actual']
    assert motion['min_speed_m_s']>0
    fixed=probe6(take)
    dump(take/'qa/powder.json',dict(areas=result,contact=hit,fixed=fixed,ballistic_grains=flight['n'],first_ejection=first,
          last_landing=last,travel_deg=motion['sweep_deg'],height=ground['after'],grains=ground['grains'],pile_mm=ground['pile_mm']))

if __name__=='__main__':compare(sys.argv[1],int(sys.argv[2]),sys.argv[3])
