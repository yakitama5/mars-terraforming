"""RunAからの変更箇所と、V7の元の動きを同じ上映Gで調べる。"""
import argparse
from pathlib import Path
import time

import cv2 as cv
import numpy as np

from audit import FIRST, LAST, image
import coast
import develop
import daylight
import ground
import plain
import plates as p
import powder
import retread
import rise


def moon_samples(g):
    # 入り口から同じ月面を追う。球上の固定点をGごとのカメラに投影。
    _,_,_,center,radius,_ = rise.state(g)
    z = rise.FOCUS-center
    z /= np.linalg.norm(z)
    x = np.cross([0.,0.,1.],z)
    x /= np.linalg.norm(x)
    y = np.cross(z,x)
    b,a = np.mgrid[-.88:.885:.024,-.88:.885:.024]
    d = a*a+b*b
    c = np.sqrt(np.maximum(0.,1.-d))
    points = center+radius*np.stack([a,b,c],axis=-1)@np.stack([x,y,z])
    u,v,_ = plain.project(points,g)
    valid = (v>=2.)&(v<p.H-2.)&(u>=2.)&(u<p.W-2.)&(d<.82)
    return (u-.5).astype('f'),(v-.5).astype('f'),valid


def moon(g, values, previous):
    u,v,mask = moon_samples(g)
    assert np.any(mask)
    stack = np.stack([cv.remap(photo.astype('f'),u,v,cv.INTER_LINEAR) for photo in values])
    current = stack[:,mask]
    result = dict(G=g, samples=int(mask.sum()), std_green=current[...,1].std(axis=1).tolist(),
                  red_blue=(current[...,2]-current[...,0]).mean(axis=1).tolist())
    if previous is not None:
        last,live = previous
        overlap = live&mask
        result.update(mae=np.abs(stack[:,overlap]-last[:,overlap]).mean(axis=(1,2)).tolist())
    return result,(stack,mask)


def gray(data):
    return cv.cvtColor(data,cv.COLOR_BGR2GRAY).astype('f')


def rim(g,values,receipt):
    # 球の縁では月の通過率と同時に空も写る。画面端で空の参照が失われる欠けを検出。
    region,_ = rise.bounds(g)
    y,x = np.mgrid[region]
    cover = np.zeros(x.shape,'f')
    for n in range(7):
        edge,_,_ = rise.coordinate(g,(n-3)/14.,x,y)
        cover += p.ease(-.78,.78,edge)/7.
        if n==3:
            radius = edge
    outside = p.ease(-2.8,-5.2,radius)
    blend = p.ease(-5.3,-2.4,radius)*receipt['rise']
    needed = (blend*(1.-cover))>.0005
    small = p.blur(outside,3.3)
    large = p.blur(outside,10.)
    direct = needed&(small<.002)
    assert receipt['side_samples']==int(direct.sum())
    if not needed.any():
        return dict(G=g,needed=0,side=0)
    weight = np.where(direct,large,small)
    # 旧画の球の外周から最も暗い空を求める。月の内側の模様は含めない。
    y0 = gray(values[0][region])
    dark = cv.erode(np.where(outside>.8,y0,255.),np.ones((53,53),'u1'))
    assert not np.any(dark[needed]==255.)
    deficit = np.array([(gray(v[region])-dark)[needed] for v in values])
    assert np.min(weight[needed])>=.002
    assert not np.any(deficit[-1]<-8.)
    row = dict(G=g,needed=int(needed.sum()),side=int(direct.sum()),min_weight=float(weight[needed].min()),
               minimum=deficit.min(axis=1).tolist(),low=(deficit<-8.).sum(axis=1).tolist())
    if g==1133:
        top = gray(values[-1])[:2,967:976]
        row['tip'] = top.astype('i').tolist()
    return row


def toe(g,images):
    # 足の最も低いところとそのすぐ下の草地。マーカーは主面と舞台の高低差から得る。
    import sweep
    t = plain.Take(g,images[0])
    images = [gray(img) for img in images]
    rows,cols = np.nonzero(t.tag==6)
    rays = p.rays(t.eye,t.rot,t.focal,p.W).reshape(4,3)
    direction = rays[1]+cols[:,None]*rays[2]+rows[:,None]*rays[3]
    world = t.eye+direction*t.d[rows,cols,None]
    near_floor = (world[:,2]-sweep.heights(world))<.12
    bottom = np.full(p.W,-1,'i')
    np.maximum.at(bottom,cols[near_floor],rows[near_floor])
    valid = np.flatnonzero((bottom>=0)&(bottom+40<p.H))
    cols = valid[:,None]
    def band(a,b,actor):
        rows = bottom[valid,None]+np.arange(a,b+1)
        tag = t.tag[rows,cols]
        test = (tag==6) if actor else np.isin(tag,[1,5])
        assert test.any()
        return dict(count=int(test.sum()),luma=[float(np.median(img[rows,cols][test])) for img in images])
    return dict(toe=band(-7,0,True),below=band(3,10,False),apart=band(30,37,False))


def occlusion(g,source,path):
    # 同じ後流を遮蔽なし、主面の深さ、草・毛を含む深さで積分し、画面上の光学厚の和を比べる。
    t = plain.Take(g,source)
    close = ground.distance(path)
    def optical(z):
        t.ground_depth = z
        field,_ = powder.clouds(t,powder.impacts())
        return float(np.sum(field[...,0],dtype=np.float64))
    return dict(open=optical(np.zeros_like(t.d)),surface=optical(t.d),
                blades=optical(np.where(close>0.,close,t.d)))


def remnant(y,reference,bright):
    # 暗い毛の前では白い塊でも画面内の最高輝度に届かない。撮り直した同じ部位と比べる。
    boosted = (p.blur(y-reference,2.)>24.)&bright
    count,_,components,_ = cv.connectedComponentsWithStats(boosted.astype('u1'))
    if count==1:
        return dict(width=0,height=0,pixels=0)
    sizes = components[1:,2:]
    w,h,area = sizes[np.argmax(sizes[:,2])]
    return dict(width=int(w),height=int(h),pixels=int(area))


def dust(g, values, receipt, blend):
    raw = p.record(g).with_suffix('.png')
    proof = p.read(ground.HOME/f'{g:04}.json')
    clean = ground.HOME/f'{g:04}.png'
    assert proof['G']==g and proof['stage']==receipt['stage']
    assert proof['blend']==blend and proof['samples']==32
    assert proof['denoising']=='OPENIMAGEDENOISE'
    assert proof['base']==p.sha(raw) and proof['camera']==p.sha(p.record(g))
    assert proof['source']==p.sha(clean)==receipt['clean']
    assert all(p.sha(p.HERE/k)==v for k,v in proof['code'].items())
    report = dict(G=g,seconds=proof['seconds'],volume_count=len(proof['bounds']),
                  stage=proof['stage'],clean=proof['source'],blades=proof['blades'],
                  removed_px=receipt['removed'],exposure=receipt.get('opacity',0.),
                  dust_px=receipt.get('dust_px',0),shade_px=receipt.get('pressure',0),
                  proof=p.sha(clean.with_suffix('.json')))
    if 1044<=g<=1050:
        report.update(toe(g,values))
    if not proof['bounds']:
        assert proof['source']==proof['base'] and proof['blades'] is None
        return report
    assert proof['blades']==p.sha(clean.with_suffix('.npz'))==receipt['blades']
    if g in (902,904,905,909,934,967,980,1005,1083,1085,1145) or 1044<=g<=1050 or 1108<=g<=1114:
        report['tau'] = occlusion(g,values[0],clean.with_suffix('.npz'))
    before,after = [gray(cv.imread(str(path))) for path in (raw,clean)]
    # 旧原画が体積を除いた同じ撮影より明るい場所。圧縮や微細な草の差を拾わない。
    bright = (p.blur(before-after,1.6)>15.) & (ground.margin(g,proof)>.9)
    y = np.stack([gray(a) for a in values])
    report['bright_px'] = int(bright.sum())
    if bright.any():
        report.update(luma=y[:,bright].mean(axis=1).tolist(),
                      high=(y[:,bright]>156.).sum(axis=1).tolist())
    if 902<=g<=912 or 1009<=g<=1024 or 1040<=g<=1055 or 1107<=g<=1115:
        reference = gray(ground.grade(g,cv.imread(str(clean))))
        report['largest'] = [remnant(component,reference,bright) for component in y]
    if 1107<=g<=1115:
        # G1111の狩人の前の孤立した増光。RunAの塊の中心に固定して前後を追う。
        x,v = 520-8*(g-1111),408+8*(g-1111)
        radial = (p.XX-x)**2 + (p.YY-v)**2
        core = radial<=7**2
        edge = (radial>=12**2)&(radial<18**2)
        report['orb'] = y[:,core].mean(axis=1).tolist()
        report['ring'] = y[:,edge].mean(axis=1).tolist()
    return report


def stack(g, photos):
    cells = []
    for label,img in zip(('V7','A','B'),photos,strict=True):
        panel = np.pad(img,((0,17),(0,0),(0,0)))
        cv.putText(panel,f'{label} G{g}',(4,len(panel)-4),0,.4,(224,226,222))
        cells.append(panel)
    return np.hstack(cells)


def panels(current,baseline,folder):
    # 動体と地平線を同じ位置で見る。月のみ追尾し、輪郭は切らない。
    def sources(g):
        return [cv.imread(str(d/f'plates/{g:04}.png')) for d in (p.ORIG,baseline,current)]
    for g in (900,903,906,909,912,915,920,922,934,967,1013,1025,1044,1048,1050,1053,
              1083,1094,1108,1111,1114,1125,1127,1130,1135,1137,1141,1144,1150,1160,1168):
        image(folder/f'full/{g:04}.png',stack(g,sources(g)))
    tips = []
    for g in range(1130,1136):
        crops = [cv.resize(im[:22,934:1010],(380,110),interpolation=cv.INTER_NEAREST) for im in sources(g)]
        tips.append(stack(g,crops))
    image(folder/'rim.png',np.vstack(tips))
    for start,end,rect in [(899,926,(436,300,520,420)),(904,911,(0,320,540,400)),
                           (918,925,(0,320,640,400)),(1009,1024,(704,421,480,225)),
                           (1040,1055,(722,302,558,274)),
                           (1103,1118,(254,265,512,284)),(1122,1169,None)]:
        for n in range(start,end+1,4):
            group = []
            for g in range(n,min(end+1,n+4)):
                if rect is None:
                    region,_ = rise.bounds(g)
                    x = int((region[1].start+region[1].stop)*.5)-126
                    y = max(0,int((region[0].start+region[0].stop)*.5)-105)
                    w,h = 252,210
                else:
                    x,y,w,h = rect
                group.append(stack(g,[im[y:y+h,x:x+w] for im in sources(g)]))
            image(folder/f'run/{n:04}.png',np.vstack(group))


def steps(rows):
    # 重い足音と着地点の時刻を別々に取り出し、演技時計から上映Gへの対応を調べる。
    placed = p.read(p.V7/'sound/placements.json')
    beats = [r for r in placed if 901<=r['event']['frame']<=1084 and (
        r['event']['label']=='地面を伝う衝撃' or r['event']['label'].startswith('マンモスの足音'))]
    stamps = [r['stage'] for r in rows]
    frames = [r['G'] for r in rows]
    assert np.min(np.diff(stamps))>0
    contacts = sorted((e['frame'],e['source']) for e in powder.impacts()
                      if e['main'] and stamps[0]<=e['frame']<=stamps[-1])
    schedule = []
    for stage,index in contacts:
        g = float(np.interp(stage,stamps,frames))
        schedule.append(dict(source=index,stage=stage,position=g))
    chase = [r for r in schedule if r['position']<1085.]
    for event,note in zip(beats,chase,strict=True):
        g = event['event']['frame']
        assert abs(note['position']-g)<=.5 and event['start_sample']==(g-1)*1600
        note.update(G=g,sample=event['start_sample'],error=g-note['position'])
    return dict(contacts=schedule,matched=len(beats),
                max_error=max(abs(r['error']) for r in chase))


def summary(soil,face):
    # 旧体積が写っていた同じ画素を版ごとに数える。近景と遠景は別々に集計。
    zones = []
    for first,last in [(906,912),(1044,1050),(1107,1115)]:
        samples = [r for r in soil if first<=r['G']<=last and r.get('bright_px')]
        counts = [r['bright_px'] for r in samples]
        peaks = [max((dict(G=r['G'],**r['largest'][k]) for r in samples),
                     key=lambda a:a['pixels']) for k in range(3)]
        zones.append(dict(first=first,last=last,px=sum(counts),
                          luma=np.average([r['luma'] for r in samples],axis=0,weights=counts).tolist(),
                          high=np.sum([r['high'] for r in samples],axis=0).tolist(),largest=peaks))
    centre = next(r for r in soil if r['G']==1111)
    disk = np.subtract(centre['orb'],centre['ring']).tolist()
    values = [r for r in face if 1135<=r['G']<=1143]
    assert len(values)==9
    def jump(k):
        return np.max(np.abs(np.diff([r[k] for r in values],axis=0)),axis=0).tolist()
    lunar = dict(first_green=values[0]['std_green'],step_green=jump('std_green'),
                 step_red_blue=jump('red_blue'),
                 max_same_point=np.max([r['mae'] for r in values[1:]],axis=0).tolist())
    return dict(zones=zones,orb_contrast=disk,moon=lunar,
                first_mass=next(r['G'] for r in soil if r['exposure']>0.),
                first_opacity_025=next(r['G'] for r in soil if r['dust_px']>0))


def compare(baseline,current,previous_order=None):
    start = time.monotonic()
    output = current/'review/revision'
    old,new = [p.read(d/'order.json') for d in (baseline,current)]
    production = p.read(current/'production.json')
    assert production['code']==develop.dependencies()
    assert [r['G'] for r in old]==[r['G'] for r in new]==list(range(FIRST,LAST+1))
    sources = {k:p.sha(p.V4/name) for k,name in (
        ('stage','scene02/motion01/stage.blend'),('land','scene03/motion01/land.blend'))}
    changes = []
    soil,face,limb = [],[],[]
    previous = None
    rows = production['rows']
    for prior,after,receipt in zip(old,new,rows,strict=True):
        g = after['G']
        assert prior['from_sha']==after['from_sha']==p.order()[g-1]['source']
        assert prior['source']==p.sha(baseline/f'plates/{g:04}.png')
        assert after['source']==p.sha(current/f'plates/{g:04}.png')==receipt['source']
        if prior['source']!=after['source']:
            assert daylight.FIRST<=g<=daylight.LAST or retread.FIRST<=g<=retread.LAST
            changes.append(g)
        if not retread.FIRST<=g<=retread.LAST:
            continue
        values = [cv.imread(str(d/f'plates/{g:04}.png')) for d in (p.ORIG,baseline,current)]
        soil.append(dust(g,values,receipt,sources['stage' if g<=1084 else 'land']))
        if rise.START<=g<=rise.END:
            limb.append(rim(g,values,receipt))
        if g>=1126:
            row,previous = moon(g,values,previous)
            face.append(row)
    assert len(soil)==retread.LAST-retread.FIRST+1
    assert {906,909,912,1044,1048,1050,1111,1127,1135,1144}.issubset(changes)
    for g in range(LAST+1,coast.END+1):
        reference = baseline/f'shore/{g:04}.png'
        assert p.sha(reference)==p.sha(coast.HANDOFF/reference.name)
        bgr,_ = p.original(g)
        assert np.array_equal(coast.after(g,bgr),cv.imread(str(reference)))
    panels(current,baseline,output)
    sky = daylight.compare(baseline,current,previous_order)
    assert sky['changes']==[g for g in changes if daylight.FIRST<=g<=daylight.LAST]
    p.save(output/'report.json',dict(daylight=sky,baseline=p.sha(baseline/'order.json'),order=p.sha(current/'order.json'),
           unchanged_sea=[LAST+1,coast.END],changes=changes,ground=soil,moon=face,rim=limb,
           scenes=sources,steps=steps(soil),summary=summary(soil,face),
           capture_seconds=sum(row['seconds'] for row in soil),
           captured=sum(row['blades'] is not None for row in soil),
           columns=['V7','RunA','RunB'],seconds=time.monotonic()-start))
    print('改訂',len(changes),'原画',len(soil),'月',len(face),'海の受け渡し',coast.END-LAST)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('baseline',type=Path,help='退避したRunAの担当分')
    cli.add_argument('--current',type=Path,default=p.OUT)
    cli.add_argument('--previous',type=Path,help='雲の改訂直前の担当分も照合する')
    args = cli.parse_args()
    compare(args.baseline,args.current,args.previous)
