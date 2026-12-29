"""顔の調整が目・手や髪全体に広がっていないことを5つの投影から確認する。"""
import sys
sys.dont_write_bytecode = True
import cv2
import numpy as np
from soft_config import ORIGINAL, FIRST, STORE, SHOTS, sha, write
import zones


def observe(f):
    zones.STORE = STORE
    with np.load(STORE/f'scan{f}.npz') as src, np.load(STORE/f'tex{f}.npz') as uv:
        x, y, z = src['xyz'].T
        p = src['focal']
        positions = np.stack((640.-p*x/z,360.+p*y/z,-z),axis=1)
        _,face,bary = zones.surfaces(positions,src['triangles'],1280,720)
        keep = uv['selected']
        vertices = np.full(len(keep),-1,'i')
        vertices[keep]=np.arange(int(keep.sum()))
        visible = (face>=0)&keep[face]
        packed = uv['coords']
        corners = packed[vertices[face[visible]]]
        q = (corners*bary[visible,:,None]).sum(1)
        center = packed.mean(1)
        nearest = np.minimum(*[np.sum((center-[cx,cy])**2,axis=1)
                               for cx,cy in ((613.,550.),(258.,542.))])
        selected = src['triangles'][keep][nearest<900].ravel()
        peak = selected[z[selected].argmax()]
        eye_center = np.rint(positions[peak,:2]).astype('i').tolist()
    eye = np.full_like(face,1.e6,dtype='f')
    aperture = np.full_like(eye,1.e6)
    for cx,cy in ((613.,523.),(258.,515.)):
        d = np.sum(((q-[cx,cy])*[.008,.0118])**2,axis=1)
        eye[visible] = np.minimum(eye[visible],d)
        core = np.sum(((q-[cx,cy+27.])/[34.,19.])**2,axis=1)
        aperture[visible] = np.minimum(aperture[visible],core)
    metrics = zones.project(f)
    objects = {k:metrics[k] for k in ('face','hair','hand','arm')}
    objects.update(eye=(eye<=.67),pupil=(aperture<1.))
    assert not np.any(objects['eye'] & ~visible)
    assert (eye[objects['pupil']]<.67).all()
    frames = [cv2.imread(str(root/f'plates/{f:04}.png')) for root in (ORIGINAL,FIRST,STORE)]
    light = [cv2.cvtColor(im.astype('f'), cv2.COLOR_BGR2GRAY) for im in frames]
    outcome = {}
    for key,area in objects.items():
        size = 1 if key=='pupil' else (3 if key=='eye' else 7)
        mask = cv2.erode(area.astype('u1'),np.ones((size,size),'u1'))>0
        if not mask.any():
            continue
        d1,d2 = [(b-light[0])[mask] for b in light[1:]]
        outcome[key] = dict(count=int(mask.sum()), first=float(d1.mean()),
                            second=float(d2.mean()), difference=float(np.abs(d2-d1).mean()),
                            p95=float(np.percentile(np.abs(d2-d1),95)))
    return dict(F=f,G=f+1384,regions=outcome,eye=eye_center,uv_sha256=sha(STORE/f'tex{f}.npz'))


def comparison(rows):
    panels = []
    for row in rows:
        f,x,y = row['F'],*row['eye']
        cells = []
        for home in (ORIGINAL,STORE,FIRST):
            frame = cv2.imread(str(home/f'plates/{f:04}.png'))
            crop = frame[y-42:y+42,x-60:x+60]
            image = cv2.resize(crop,None,fx=3,fy=3,interpolation=cv2.INTER_LINEAR)
            cv2.putText(image,f'G{f+1384}   {home.name}',(8,19),0,.5,(220,224,230),1,cv2.LINE_AA)
            cells.append(image)
        panels.append(np.hstack(cells))
    assert cv2.imwrite(str(STORE/'eyes.png'),np.vstack(panels))


if __name__=='__main__':
    rows = [observe(f) for f in SHOTS]
    comparison(rows)
    write(STORE/'boundaries.json',rows)
    for row in rows:
        print('VERIFIED',row['F'],{k:(v['count'],round(v['difference'],3)) for k,v in row['regions'].items()})
