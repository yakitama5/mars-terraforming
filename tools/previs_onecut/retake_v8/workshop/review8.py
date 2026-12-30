"""同じ上映コマに戻して試写候補の絵と測光を並べる。"""
import sys
import cv2
import numpy as np

sys.dont_write_bytecode = True
from library8 import OUT, NEGATIVE, BASE, FIRST, ENTRY, EXIT, TESTS, RETURN, load, write, sha
from lift8 import START, PILOT, BOUNCE
from closing8 import STAY
from neutral8 import CONTROL
from lining8 import LINING, FAR, HIGH, PILOTS, selected
from reveal8 import PICKS, FIRST_RIB, LAST_RIB, RISE
from measure8 import luma, room, wire

cv2.setNumThreads(1)


def original(g):
    p = NEGATIVE/f'{g:04}.png'
    assert sha(p)==load(NEGATIVE.parent/f'log/{g:04}.json')['source']
    return cv2.imread(str(p))


def candidate(name, g):
    path = OUT/name/f'prints/{g:04}.png'
    log = load(path.with_suffix('.json'))
    assert log['G']==g and log['take']==name and log['source']==sha(path)
    for filename,signature in log['recipe'].items():
        assert sha(BASE/'retake_v8/workshop'/filename)==signature
    raw = OUT/name/f'frames/{g-FIRST+1:04}.json'
    assert sha(raw)==log['receipt']
    assert sha(raw.with_suffix('.png'))==log['raw']
    if name==STAY:
        assert log['control'] in (CONTROL,BOUNCE)
        control = OUT/log['control']
        assert log['control_sha']==sha(control/f'prints/{g:04}.png')
        assert log['control_receipt']==sha(control/'frames'/raw.name)
        assert log['control_raw']==sha(control/'frames'/raw.with_suffix('.png').name)
        assert log['wire']==sha(OUT/f"ribs/{log['F']:04}.npz")
    return cv2.imread(str(path)),load(raw)


def caption(image, title):
    top = np.full((26,image.shape[1],3),18,'u1')
    cv2.putText(top,title,(8,18),cv2.FONT_HERSHEY_SIMPLEX,.48,(237,237,237),1,cv2.LINE_AA)
    return np.vstack([top,image])


def sample(f, image, kind, lead):
    if kind=='small':
        return cv2.resize(image,(240,135),interpolation=cv2.INTER_AREA)
    if kind=='quarter':
        return cv2.resize(image,(320,180),interpolation=cv2.INTER_AREA)
    if kind=='full':
        return image
    w,h = (414,285) if f<START else (322,586)
    if f<180:
        x,y = {67:(1120,394),87:(1040,316),125:(993,353),160:(955,314)}[f]
    elif f<START:
        x,y = lead[:2]
    else:
        x,y = 642,355
    x,y = int(np.clip(x-w/2,0,1280-w)),int(np.clip(y-h/2,0,720-h))
    return image[y:y+h,x:x+w]


def trial(kind, takes):
    assert kind in ('desk','lift','rise') and takes and all(n.isidentifier() for n in takes)
    home = OUT/'trial'/('-'.join(takes))
    home.mkdir(exist_ok=True,parents=True)
    depth = load(OUT/'depth.json')
    frames = dict(desk=TESTS,lift=PILOT,rise=PICKS)[kind]
    atlas = {'small':[],'detail':[]}
    if kind=='rise':
        atlas['quarter'] = []
    reports = []
    for f in frames:
        g = f+FIRST-1
        old = original(g)
        lead = depth[f-45]['lead'] if f<=EXIT else None
        pool = {'V7':old}
        row = dict(F=f,G=g,readings={})
        for name in takes:
            new,rec = candidate(name,g)
            pool[name] = new
            info = room(f,old,new,rec)[0] if kind=='desk' else wire(f,old,new,rec)
            row['readings'][name] = dict(measures=info,difference=float(cv2.absdiff(old,new).mean()),
                                         Y=float(luma(new).mean()),old_Y=float(luma(old).mean()))
        reports.append(row)
        for scale in (*atlas,'full'):
            cells = [caption(sample(f,img,scale,lead),f'{key}     G{g}   F{f}')
                     for key,img in pool.items()]
            joined = np.hstack(cells)
            if scale=='full':
                assert cv2.imwrite(str(home/f'{g:04}.png'),joined)
            else:
                atlas[scale].append(joined)
        print('MEASURED',g,flush=True)
    for scale,tiles in atlas.items():
        n = len(tiles) if scale=='small' else 4 if scale=='quarter' else 3
        for i in range(0,len(tiles),n):
            assert cv2.imwrite(str(home/f'{scale}_{i//n}.png'),np.vstack(tiles[i:i+n]))
    write(home/'trial.json',reports)
    if kind=='rise' and tuple(takes)==(BOUNCE,RISE):
        outline(home)


def outline(home):
    """図面から離れる最初の1秒半。両端は同じ値で二回露光して差の基準にする。"""
    rows = []
    previous = {}
    labels = ('V7',BOUNCE,RISE)
    for f in range(FIRST_RIB,LAST_RIB+1):
        g = f+FIRST-1
        old = original(g)
        control,base = candidate(BOUNCE,g)
        trial,shot = candidate(RISE,g)
        before,after = base['lift8'],shot['lift8']
        assert base['camera']==shot['camera'] and base['launch']==shot['launch']
        if f in (FIRST_RIB,LAST_RIB):
            assert dict(before,take=RISE,chalk=0.)==after
            assert base['lights']==shot['lights']
        measured = wire(f,old,control,base)
        bright = wire(f,old,trial,shot)
        assert measured['before']==bright['before']
        readings = [measured['before'],measured['after'],bright['after']]
        delta = cv2.absdiff(control,trial)
        row = dict(F=f,G=g,degrees=shot['launch']['degrees'],chalk=after['chalk'],
                   lamp=after['light_ratio'],phase=after['phase'],reflection=after['reflection'],
                   mean_delta=float(delta.mean()),peak_delta=int(delta.max()),images={})
        for key,image,value in zip(labels,(old,control,trial),readings,strict=True):
            y = luma(image)
            scores = dict(rim=value['rim_contrast'],paper=value['base'],Y=float(y.mean()),
                          white=int((image==255).all(axis=2).sum()))
            if key in previous:
                scores['step'] = float(cv2.absdiff(y,previous[key]).mean())
            previous[key] = y
            row['images'][key] = scores
        rows.append(row)
    write(home/'transition.json',rows)


def strips():
    """上がV7、下がV8。同じ大きさ・位置のまま境界の前後を1コマ刻みで並べる。"""
    root = OUT/'strips'
    root.mkdir(exist_ok=True)
    tracks = [('moon',46,610,242),('entry',53,1144,516),('rack',63,1040,340),
              ('chin',127,923,330),('reach',180,780,483),
              ('mark',268,757,461),('release',301,685,420),('change',363,901,602),
              ('withdraw',389,746,643),('ink',419,718,333),
              ('rise',428,720,165),('count',467,625,498),('turn',472,628,492),
              ('tower',486,653,266),
              ('surface',500,644,266),('handoff',538,662,353),
              ('rail',497,640,500),('lock',509,640,500),
              ('frame',521,640,503),('hull',533,640,512),('closure',538,640,516),
              ('seam',94,1170,607),('arm',156,1154,549),('hem',228,1089,586),
              ('vest',258,1093,485),('wrist',303,1057,442),('thread',303,1196,239),
              ('outline',438,648,383),('paper',454,638,354),
              ('ear',225,954,209),('square',338,170,654),('reflection',348,155,571),
              ('trace',315,739,437),('graphite',331,717,493),('crest',128,1013,196)]
    for label,start,cx,cy in tracks:
        u,v = int(np.clip(cx-122,0,1280-244)),int(np.clip(cy-83,0,720-166))
        cells = []
        for f in range(start,start+12):
            g = f+FIRST-1
            old = original(g)
            new = cv2.imread(str(OUT/f'plates/{g:04}.png'))
            pair = np.vstack([img[v:v+166,u:u+244] for img in (old,new)])
            cells.append(caption(pair,f'G{g}     F{f}'))
        sheet = np.vstack([np.hstack(cells[:6]),np.hstack(cells[6:])])
        assert cv2.imwrite(str(root/f'{label}.png'),sheet)


def lining(mode):
    """裏地だけを再採光した時に、他の面の照明や芝居に変化がないか調べる。"""
    assert mode in ('pilot','full')
    home = OUT/'trial'/f'{RETURN}-{LINING}'
    home.mkdir(exist_ok=True,parents=True)
    rows,plates = [],[]
    for f in PILOTS if mode=='pilot' else sorted(selected()):
        g = f+FIRST-1
        old = original(g)
        book,_ = candidate(RETURN,g)
        now,_ = candidate(LINING,g)
        with np.load(OUT/f'lining/{f:04}.npz',allow_pickle=False) as a:
            rest = a['rest']
            keep = (rest[:,1]>FAR)&(rest[:,2]<HIGH)
            x,y = a['x'][keep],a['y'][keep]
        before,after = luma(book),luma(now)
        delay = cv2.absdiff(before,after)
        mask = np.zeros(delay.shape,'u1')
        mask[y,x] = 1
        far = cv2.dilate(mask,np.ones((41,41),'u1'))==0
        row = dict(F=f,G=g,visible=len(x),off_mean=float(delay[far].mean()),
                   off_peak=float(delay[far].max()),body_pixels=int(np.count_nonzero(mask)))
        if len(x):
            row['Y'] = [float(np.median(plane[y,x])) for plane in (luma(old),before,after)]
            row['reduction'] = float((before[y,x]-after[y,x]).mean())
        rows.append(row)
        if f in PILOTS:
            u,v = (int(np.median(x)),int(np.median(y))) if len(x) else (1250,624)
            i,j = min(1280-318,max(0,u-159)),min(720-154,max(0,v-77))
            plates.append(np.hstack([caption(im[j:j+154,i:i+318],f'{name}    G{g}  F{f}')
                          for im,name in ((old,'V7'),(book,RETURN),(now,LINING))]))
    for i in (0,4):
        assert cv2.imwrite(str(home/f'lining_{i//4}.png'),np.vstack(plates[i:i+4]))
    write(home/f'{mode}.json',rows)
    print('VERIFIED 裏布',mode,len(rows),sum(r['visible'] for r in rows),flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['strips']:
        strips()
    elif sys.argv[1]=='lining':
        lining(sys.argv[2])
    else:
        trial(sys.argv[1],sys.argv[2:])
