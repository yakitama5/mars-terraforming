"""横移動を実撮影の投影と粒の画像照合で確認。被写体の時計と露出はAと同一。"""
import argparse
import json
import cv2
import numpy as np
from quality import ASSETS,ROOT,cast,read,sha,view,stamp
from retreat_check import BOARD,screen,ground,Floor,camera06
from slide_rail import START,END,FIRST,LAST,VISIBLE,TRAVEL,fraction,path

PANELS = [(1,6,19,29,39),(54,70,83,87,88)]


def design(rail):
    t = rail[:,0]
    a = rail[:,1:]
    b = path(t,a)
    delta = b[:,:3]-a[:,:3]
    axis = camera06.rotation(*a[0,3:5])[:,0]
    assert np.max(np.linalg.norm(delta-np.outer(delta@axis,axis),axis=1))<1.e-12
    assert np.all(np.diff((delta@axis)[t<=END])<=1.e-12)
    assert np.array_equal(b[t>=END],a[t>=END])
    assert np.array_equal(b[:,3:],a[:,3:])
    point = np.array([[0.,0.,0.]])
    i,j = t.searchsorted([START,END])
    px = screen(b[j],point)[0]-screen(b[i],point)[0]
    assert abs(px[1])<1.e-8 and 40<px[0]<50
    def speed(time):
        u = (time-START)/(END-START)
        return float(px[0]*30*u*u*(1.-u)**2/(END-START))
    peak = (START+END)/2.
    grid = ground(a[0],Floor(),1)
    left,right = screen(b[i],grid),screen(b[j],grid)
    good = ((left>=0)&(left<[1280.,720.])&(right>=0)&(right<[1280.,720.])).all(axis=1)
    sigma = np.percentile((right-left)[good,0],[5,50,95]).tolist()
    assert 40<sigma[1]<50
    return b,dict(travel_mm=1000*TRAVEL,projected_px=float(px[0]),peak_px_per_frame=speed(peak),
                  peak_at=peak,at_f29_px_per_frame=speed(29.),start_frame=START,end_frame=END,
                  reference_xy=[0.,0.],reference_grid_px=sigma,grid_points=int(good.sum()),
                  reference_remaining_px=[[f,float(px[0]*fraction(f))]for f in sum(PANELS,())],
                  original_from=88,source=[FIRST,LAST],used=[VISIBLE,LAST],
                  note='センサー右方向にずらした位置から左に移動。原点にある砂は右に流れる。'
                       '投影幅の測定は接地点の原点、地表格子の変位は5、50、95パーセンタイル。')


def verify(folder):
    rail = np.array(read(BOARD/'rail.json')['samples'])
    t,a = rail[:,0],rail[:,1:]
    b,metrics = design(rail)
    shifted = read(folder/'rail.json')
    assert np.max(abs(np.asarray(shifted['samples'])-np.c_[t,b]))<1.e-10
    assert not any(shifted['end_delta'].values())
    source = read(BOARD/'rail.json')['initial']
    sweep = read(folder/'sweep.json')
    proof = np.array(sweep['samples'])
    assert sweep['aperture_vertices']==2256 and proof.shape==(282,6)
    assert np.array_equal(proof[:,0],(np.arange(1,95)[:,None]+[-.25,0.,.25]).ravel())
    guide = b[t.searchsorted(proof[:,0])]
    position = np.max(np.abs(proof[:,1:4]-guide[:,:3]))
    focus = np.max(np.abs(proof[:,4]-guide[:,6]))
    stop = np.max(np.abs(proof[:,5]-guide[:,7]))
    orientation = np.max(abs(np.asarray(source['rotation_quaternion_wxyz'])-
                             np.array(shifted['initial']['rotation_quaternion_wxyz'])))
    assert position<1e-6 and focus<1e-6 and stop<1.e-5 and orientation==0.
    assert sweep['end']['camera_world']==source['camera_world']
    shadow = read(folder/'clearance.json')
    assert shadow['separation_mm']>0. and shadow['samples']==282 and shadow['boot_nodes']==0
    hit = read(folder/'contact.json')
    assert hit['first_frame']==94
    config = read(folder/'camera.json')
    reference = read(BOARD/'camera.json')
    for key in config.keys()-{'inputs','sources'}:
        assert config[key]==reference[key],key
    for label in ('inputs','sources'):
        for file,digest in config[label].items():
            assert sha(ROOT/file)==digest,file
    for name in ('gloves','plss','scree','surface','handles','track','contact','details'):
        assert sha(folder/(name+'.json'))==sha(BOARD/(name+'.json')),name
    metrics.update(separation_mm=shadow['separation_mm'],boot_nodes=shadow['boot_nodes'],
                   samples=shadow['samples'],guard_mm=shadow['guard_mm'],terrain_mm=shadow['terrain_mm'],
                   focus_error=float(focus),position_error=float(position),rotation_error=float(orientation),
                   stop_error=float(stop),contact_frame=hit['first_frame'],film_fps=config['fps'])
    return metrics


def matches(ref,moved):
    """粒の模様だけで同じ視野の位置を推定。初期位置や探索窓にカメラの測定値は使わない。"""
    a,b = (cv2.cvtColor(im,cv2.COLOR_RGB2GRAY)for im in (ref,moved))
    shifts = []
    for y in (96,184,272,360,448,536,624):
        for x in (180,360,540,720,900,1080):
            tile = a[y-36:y+36,x-64:x+64]
            region = b[y-40:y+40,x-124:x+124]
            corr = cv2.matchTemplate(region,tile,cv2.TM_CCOEFF_NORMED)
            _,score,_,(u,v) = cv2.minMaxLoc(corr)
            if score<.3 or u in (0,120) or v in (0,8):
                continue
            def sub(row):
                a,b,c = row
                curvature = a-2.*b+c
                return .5*(a-c)/curvature if curvature<-.00001 else 0.
            offset = 60-u-sub(corr[v,u-1:u+2])
            shifts.append((offset,v-4+sub(corr[v-1:v+2,u]),score))
    assert len(shifts)>=24,len(shifts)
    x,y,quality = np.array(shifts).T
    return dict(matches=len(shifts),remaining_px=np.percentile(x,[5,50,95]).tolist(),
                y_p95=float(np.percentile(abs(y),95)),score=float(np.median(quality)))


def plates(folder,dest):
    # 同一コマの左が元の構図、右が移動後。比較の文字を本番原画に入れない。
    for i,frames in enumerate(PANELS,1):
        rows = []
        for f in frames:
            pair = []
            for location,label in ((BOARD,'A'),(folder,'D')):
                pic = cv2.imread(str(location/'frames'/f'{f:04}.png'))
                tile = cv2.resize(pic,(448,252),interpolation=cv2.INTER_AREA)
                stamp(tile,f'{label}  F{f:03}',9,22)
                pair.append(tile)
            rows.append(np.hstack(pair))
        assert cv2.imwrite(str(dest/f'slide{i}.jpg'),np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,96])
    rows = []
    for f in (6,19,29,39,54,70,83,87):
        pair = []
        for location in (BOARD,folder):
            pic = cv2.imread(str(location/'frames'/f'{f:04}.png'))
            pair.append(cv2.resize(pic,(240,135),interpolation=cv2.INTER_AREA))
        rows.append(np.hstack(pair))
    assert cv2.imwrite(str(dest/'small.png'),np.vstack(rows))


def inspect(take,trial=False):
    assert take.startswith('Slide') and take.isidentifier()
    folder = ASSETS/'scene06'/take
    dest = folder/'qc'
    dest.mkdir(exist_ok=True,parents=True)
    info = verify(folder)
    gate = sha(folder/'camera.json')
    samples = []
    frames = sorted(int(p.stem)for p in (folder/'frames').glob('*.json'))
    assert set(sum(PANELS,())).issubset(frames)
    if not trial:
        assert set(range(FIRST,LAST+1)).issubset(frames)
    seen = set()
    for f in frames:
        name = f'{f:04}.png'
        ref,old = view(BOARD/'frames'/name)
        moved,rec = view(folder/'frames'/name)
        assert rec['frame']==f and rec['G']==2280+f and rec['identity']==gate
        assert rec['sha256'] not in seen
        seen.add(rec['sha256'])
        assert rec['linear']['npz']==sha(folder/'frames'/f'{f:04}.npz')
        assert rec['body']==old['body'] and rec['optics']==old['optics']
        for key in rec['camera'].keys()-{'camera_world','position_m'}:
            assert rec['camera'][key]==old['camera'][key],(f,key)
        mae = float(cv2.absdiff(ref,moved).mean())
        if f>LAST:
            assert rec['camera']==old['camera'] and mae<.2,(f,mae)
        measurement = matches(ref,moved)
        assert cast(moved)<.001
        samples.append(dict(frame=f,sha=rec['sha256'],mae=mae,**measurement))
    expected = fraction(np.array(frames))*info['projected_px']
    measured = np.array([d['remaining_px'][1]for d in samples])
    assert np.max(abs(measured-expected))<2., (measured-expected)
    info.update(image_travel_px=float(measured[0]-measured[frames.index(87)]),
                after_smoke_240px=float((measured[frames.index(29)]-measured[frames.index(87)])*240/1280),
                max_y_p95=float(max(d['y_p95']for d in samples)),
                max_error_to_reference_px=float(np.max(abs(measured-expected))))
    plates(folder,dest)
    report = dict(trial=trial,changed=[FIRST,LAST],slide=info,records=samples)
    (dest/'review.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
    print('VERIFIED',take,len(samples),'frames',info)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('take')
    parser.add_argument('--trial',action='store_true')
    args = parser.parse_args()
    inspect(args.take,args.trial)
