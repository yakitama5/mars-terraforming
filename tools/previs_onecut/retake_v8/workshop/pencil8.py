"""定規の下から現れる黒鉛を原寸で検査する。計測線を上映画に書き込まない。"""
import sys
import cv2
import numpy as np

sys.dont_write_bytecode = True
from library8 import ASSETS, OUT, FIRST, RETURN, load, write
from review8 import original, candidate, caption
from lining8 import LINING, selected
from graphite8 import MARK, START_PEN, END_PEN, PICKS
from fibre8 import FIBRE
from measure8 import luma, room as detail


def line(camera, length, room):
    # drafting.guide の製図座標。紙と同じ台に置き、各時刻の実カメラへ投影する。
    w,x,y,z = room['rotation']
    assert x==y==0.
    u,v = 1.-2.*z*z,2.*z*w
    rot = np.array([[u,-v,0.],[v,u,0.],[0.,0.,1.]])
    base = rot@np.array([.205,.397,.7826])+room['origin']
    axis = rot@np.array([-1.,.286,0.])/np.sqrt(1.+.286**2)
    along = np.linspace(0.,length,180)
    points = base+axis*along[:,None]/1000.
    view = np.linalg.inv(camera['camera_world'])
    focal = 640.*camera['projection'][0][0]
    x,y,z = (points@view[:3,:3].T+view[:3,3]).T
    uv = np.stack([640.-focal*x/z,360.+focal*y/z],axis=-1)
    return uv,along


def darkening(f, images, uv, along, paper):
    """両側とも紙だけの場所で、線の中心付近と隣接する紙の明るさを比べる。"""
    if along[-1]<10.:
        return dict(count=0)
    d = uv[0]-uv[-1]
    normal = np.array([-d[1],d[0]])/np.linalg.norm(d)
    offsets = np.array([-5.,-4.,-3.,-.35,0.,.35,3.,4.,5.])
    locations = (uv[:,None,:]-.5+offsets[None,:,None]*normal).astype('f')
    with np.load(OUT/f'visibility/{f:04}.npz',allow_pickle=False) as a:
        label = a['label']
    keep = (cv2.remap(label,locations,None,cv2.INTER_NEAREST)==paper).all(axis=1)
    keep &= (along>=5.)&(along<=along[-1]-5.)
    result = dict(count=int(keep.sum()))
    if keep.any():
        for name,image in images.items():
            y = cv2.remap(luma(image),locations,None,cv2.INTER_LINEAR)[keep]
            sides = np.median(y[:,[0,1,2,6,7,8]],axis=1)
            score = sides-y[:,3:6].min(axis=1)
            result[name] = dict(paper=float(np.median(sides)),contrast=float(np.median(score)),
                                weak=float(np.percentile(score,10)))
    # 圧が抜ける7.8 mmの終端は約6.7画素。印刷線へ合流する端そのものを
    # 外し、そこから紙の内側へ1画素刻みで6本の断面をとる。
    if 318<=f<=344:
        points = uv[-1]-.5+np.arange(1.,7.)[:,None]*d/np.linalg.norm(d)
        side = np.array([-4.,-3.,-2.,-.35,0.,.35,2.,3.,4.])
        grid = (points[:,None,:]+side[None,:,None]*normal).astype('f')
        bare = cv2.remap(label,grid,None,cv2.INTER_NEAREST)==paper
        assert bare.all(),f
        for name,image in images.items():
            y = cv2.remap(luma(image),grid,None,cv2.INTER_LINEAR)
            sides = np.median(y[:,[0,1,2,6,7,8]],axis=1)
            result[name]['taper'] = (sides-y[:,3:6].min(axis=1)).tolist()
    return result


def inspect(mode, take=MARK):
    assert mode in ('book','pilot','full')
    assert take in (MARK,FIBRE) and (mode!='book' or take==MARK)
    home = OUT/'trial'/f'{RETURN}-{take}'
    home.mkdir(exist_ok=True,parents=True)
    room = load(ASSETS/'v4_retake_assets/scene04/stage01/room.json')
    chart = load(OUT/'visibility/labels.json')
    paper = chart['labels'].index('paper')
    depth = load(OUT/'depth.json')
    hem = selected()
    rows,cover = [],[]
    sequence = sorted(PICKS) if mode=='pilot' else range(START_PEN,END_PEN+1)
    for f in sequence:
        g = f+FIRST-1
        name = LINING if mode!='book' and f in hem else RETURN
        ref,raw = candidate(name,g)
        assert raw['graphite']['opacity']==1.
        uv,along = line(raw['camera'],raw['graphite']['millimetres'],room)
        row = dict(F=f,G=g,control=name,start=uv[0].tolist(),end=uv[-1].tolist())
        if f<=307:
            lead = depth[f-45]['lead']
            row['projected_tip_error'] = float(np.linalg.norm(uv[-1]-lead[:2]))
            assert row['projected_tip_error']<.08
        images = dict(V7=original(g),control=ref)
        if mode!='book':
            image,shot = candidate(take,g)
            images[take] = image
            for key in ('knuckle40','graphite','camera'):
                assert raw[key]==shot[key],(f,key)
            if take==MARK:
                assert raw['lights']==shot['lights']
            else:
                assert dict(shot['lights'],Print=shot['fibre8']['prior'])==raw['lights']
                row['lamp'] = shot['fibre8']
                if f in PICKS:
                    images[MARK] = candidate(MARK,g)[0]
            row['material'] = shot['graphite8']
            area = np.ones(ref.shape[:2],'u1')
            a,b = np.rint(uv[[0,-1]]-.5).astype(int)
            cv2.line(area,a,b,0,16)
            delta = cv2.absdiff(luma(ref),luma(image))
            row['off_mean'] = float(delta[area>0].mean())
            row['off_peak'] = float(delta[area>0].max())
            row['mean_delta'] = float(delta.mean())
            if f in PICKS:
                parts,_ = detail(f,ref,image,shot)
                row['regions'] = {k:parts[k] for k in ('paper','pencil','ruler','right','left') if k in parts}
                u,v = np.rint(uv.mean(axis=0)).astype(int)
                x,y = min(960,max(0,u-160)),min(568,max(0,v-76))
                crops = []
                frames = [('V7',images['V7']),(name,ref),(MARK,images[MARK])]
                if take==FIBRE:
                    frames.append((FIBRE,image))
                for tag,pic in frames:
                    crops.append(caption(pic[y:y+152,x:x+320],f'{tag}   G{g}   F{f}'))
                cover.append(np.hstack(crops))
        row['detail'] = darkening(f,images,uv,along,paper)
        rows.append(row)
    write(home/f'{mode}.json',rows)
    print('VERIFIED 線の投影',mode,len(rows),flush=True)
    if cover:
        assert len(cover)==6
        assert cv2.imwrite(str(home/'line.png'),np.vstack(cover))


if __name__=='__main__':
    inspect(*sys.argv[1:])
