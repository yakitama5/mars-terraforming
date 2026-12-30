"""G481〜751。雲が薄い位置、星と重なる位置、空と測定済みの地物を別々に検査。"""
from concurrent.futures import ThreadPoolExecutor

import cv2 as cv
import numpy as np

import audit
import day
import plain
import plates as p

FIRST, LAST = 481, 751
LEFT = {610:(307,397,137,79), 682:(542,373,109,60)}
STARS = {538:(310,422), 567:(338,423)}


def colors(images, area):
    assert area.any()
    samples = [im[area][:, ::-1].astype('f') for im in images]
    def ratio(rgb):
        r,g,b = rgb.T
        return float(np.mean((b-r>18.) & (g-r>12.)))
    return dict(pixels=int(area.sum()), rgb=[np.round(im.mean(axis=0,dtype=np.float64),1).tolist() for im in samples],
                cyan=[ratio(im) for im in samples])


def inspect(g, images, sky, direct, shade):
    # 調整前の光量を使い、比較する場所が版ごとにずれないようにする。
    x,y,w,h = LEFT[g]
    part = np.zeros(sky.shape,bool)
    part[y:y+h,x:x+w] = True
    density = direct+shade
    lit = direct/np.maximum(density,.0001)
    row = dict(G=g, rectangle=[x,y,w,h], frame=colors(images,part),
               bank=colors(images,part & (density>.36)),
               sun=colors(images,sky & (direct>.38) & (lit>.74)),
               shadow=colors(images,sky & (shade>.55) & (lit<.22)))
    if g==610:
        patch = [audit.detail(frame[515:561,110:311]) for frame in images]
        row.update(low_peak=[float(v.max()) for v in patch], low_bright=[int((v>175.).sum()) for v in patch])
    return row


def star(g, images):
    x,y = STARS[g]
    peak = []
    for frame in images:
        spot = audit.detail(frame[y-2:y+3,x-2:x+3])
        peak.append(float(spot[2,2]-np.median(spot)))
    return dict(G=g, x=x, y=y, contrast=peak)


def pair(g, baseline, current):
    frames = [cv.imread(str(root/f'plates/{g:04}.png')) for root in (baseline,current)]
    if g>=578:
        with np.load(p.OUT/f'projection/{g:04}.npz',allow_pickle=False) as data:
            sky = data['tag']==0
    else:
        sky = np.ones((p.H,p.W),bool)
    raw = day.render(g)
    direct,shade,ice,bright,dark = day.layers(raw)
    # 縁の照り返しの半径も含めて空の保護領域を調べる。測定済みの地物には許容差を入れない。
    cloud = ((direct+shade+bright+dark)>0.).astype('u1')
    clear = sky & (ice==0.) & (cv.dilate(cloud,np.ones((41,41),'u1'))==0)
    changed = cv.absdiff(*frames).max(axis=2)>0
    assert not np.any(changed & (~sky | clear)), g
    record = dict(G=g, protected=int((~sky).sum()), clear=int(clear.sum()), changed=int(changed.sum()),
                  shift=float(audit.detail(frames[1]).mean()-audit.detail(frames[0]).mean()))
    if g in LEFT or g in STARS:
        origin,_ = p.original(g)
        images = [origin,*frames]
        take = plain.Take(g,origin) if g>=578 else None
        for adapted, expected in zip((False,True),frames,strict=True):
            light,_ = day.grade(g,origin,take.tag if take else None,raw,balanced=adapted)
            if take:
                light += plain.strata(take)[0]
            assert np.array_equal(p.expose(origin,light),expected)
        record['matched_both'] = True
        if g in LEFT:
            record['color'] = inspect(g, images, sky, direct, shade)
        else:
            record['star'] = star(g, images)
    return record


def panels(baseline, current):
    folder = current/'review/daylight'
    def stripe(g,rect=None):
        panels = []
        for label,root in zip(('V7','A','new'),(p.ORIG,baseline,current),strict=True):
            src = cv.imread(str(root/f'plates/{g:04}.png'))
            if rect is not None:
                x,y,w,h = rect
                src = src[y:y+h,x:x+w]
            tile = np.pad(src,((0,17),(0,0),(0,0)))
            cv.putText(tile,f'{label}  G{g}',(4,len(tile)-4),0,.4,(222,225,217))
            panels.append(tile)
        return np.hstack(panels)
    for g in (508,538,567,578,610,643,682,706,730,752):
        audit.image(folder/f'full/{g:04}.png',stripe(g))
    for g,rect in [(481,(80,340,452,199)),(538,(140,350,315,145)),(567,(163,338,332,167)),
                   (578,(90,385,414,199)),(610,(72,352,434,240)),(667,(280,315,407,237)),
                   (682,(360,325,420,232)),(688,(385,328,421,227)),(730,(738,0,491,210)),
                   (751,(754,0,513,182))]:
        for a in (g-4,g,g+4):
            audit.image(folder/f'run/{a:04}.png',np.vstack([stripe(n,rect) for n in range(a,a+4)]))


def compare(baseline, current, previous=None):
    # AからBへの変更は地上と月だけ。必要なら直前の台帳とも全コマを照合して比較元を保証。
    origin = None
    if previous is not None:
        old,prior,new = [p.read(root/'order.json') for root in (baseline,previous,current)]
        for a,b,c in zip(old,prior,new,strict=True):
            g = a['G']
            assert b==(a if FIRST<=g<=LAST else c)
            assert b['source']==p.sha(previous/f'plates/{g:04}.png')
        origin = p.sha(previous/'order.json')
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(lambda g:pair(g,baseline,current),range(FIRST,LAST+1)))
    panels(baseline,current)
    changes = [r['G'] for r in rows if r['changed']]
    assert {538,567,610,682}.issubset(changes)
    return dict(previous=origin, columns=['V7','RunA','current'], changes=changes,
                protected=sum(r['protected'] for r in rows), clear=sum(r['clear'] for r in rows),
                peak_step=float(np.max(np.abs(np.diff([0.]+[r['shift'] for r in rows]+[0.])))),
                rows=rows)


def anchor(g):
    # G610 の左の積雲の風上を通る光線上、風向きの奥行き 2.48 km に測定点を置く。
    start,rot,focal = p.camera(610)
    side,front = np.array([.30069,-.95371,0.]),np.array([.95371,.30069,0.])
    origin = start+np.array([0.,0.,24.])
    ray = rot @ [(362.5-640.)/focal,(360.-435.5)/focal,-1.]
    point = origin+ray*((2480.-origin@front)/(ray@front))
    wind = (31.-.027*point[2])*side+11.*front
    world = point+wind*((g-610.)/30.)
    return np.array(plain.project(world-[0.,0.,24.],g)[:2])-.5


def trace(g, first, middle, last):
    # 同じ風上の点に追従する窓の中で、往復で0.5画素以内に戻る特徴点だけを調べる。
    points = cv.goodFeaturesToTrack(middle,80,.009,5,blockSize=5)
    row = dict(G=g, n=0, light=float(middle.mean()-.5*(first.mean()+last.mean())))
    if points is None:
        return row
    center = np.ascontiguousarray(points[:,0,:])
    def follow(image):
        options = dict(winSize=(15,15),maxLevel=2)
        target,a,e = cv.calcOpticalFlowPyrLK(middle,image,center,None,**options)
        check,b,f = cv.calcOpticalFlowPyrLK(image,middle,target,None,**options)
        ok = (a[:,0]>0)&(b[:,0]>0)&(e[:,0]<12.)&(f[:,0]<12.)
        ok &= np.linalg.norm(check-center,axis=1)<.5
        return target,ok
    before,left = follow(first)
    after,right = follow(last)
    valid = left&right
    row['n'] = int(valid.sum())
    if row['n']>=6:
        drift = (after-before)[valid]*.5
        row.update(residual=np.median(drift,axis=0).tolist(),
                   speed_error=float(np.median(np.linalg.norm(drift,axis=1))))
    return row


def follow_cloud(frames):
    # 速度の基準は積雲が現れた後、姿が稜線や画面端に隠れる前まで。
    rows = []
    previous = []
    for g,wide in frames:
        xy = anchor(g)
        views = [cv.getRectSubPix(cv.cvtColor(side,cv.COLOR_BGR2GRAY),(133,77),xy)
                 for side in np.hsplit(wide,2)]
        previous.append(views)
        if len(previous)==3:
            point = anchor(g-1)
            delta = (xy-anchor(g-2))*.5
            rows.append(dict(G=g-1, xy=point.tolist(), speed=delta.tolist(),
                             versions=[trace(g-1,*strip) for strip in zip(*previous,strict=True)]))
            previous.pop(0)
    assert [r['G'] for r in rows]==list(range(521,730))
    return dict(rectangle=[133,77], columns=['RunA','current'], rows=rows)
