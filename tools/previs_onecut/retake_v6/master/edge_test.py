"""窓の全ての縁を追い、元の線より明暗の大きい1画素の突起を一覧にする。"""
from timeline import *
from rebound import previous,expose
import numpy as np
import skylight
from concurrent.futures import ThreadPoolExecutor

POINTS={74:(305,316),114:(274,289),115:(274,289),116:(372,171),120:(369,160),124:(366,160),
        135:(357,164),136:(355,164),137:(354,164),138:(352,164),190:(239,120),200:(220,82),220:(138,54)}
cv2.setNumThreads(1)

def sharp(img):
    z=img[:,:,::-1]@np.array([.2126,.7152,.0722],dtype='f')
    n=np.array([[0,1,0],[1,0,1],[0,1,0]],np.uint8)
    lo=cv2.erode(z,n)-z
    hi=z-cv2.dilate(z,n)
    return z,np.maximum(0.,np.maximum(lo,hi))

def count(f):
    image=get(old(4,f))
    update=skyplate.expose(image,4,f,{})
    a=skylight.opening(f,*image.shape[:2])
    b=skylight.optical_mask(a)
    mixed=(b>0)&(b<1.)
    sel=mixed & (a==1)
    if not mixed.any():return dict(f=f,affected=0,worst=[])
    src,low=sharp(image)
    res,high=sharp(update)
    gain=np.where(mixed,high-low,0.)
    xys=[]
    for i in range(4):
        y,x=np.unravel_index(np.argmax(gain),gain.shape)
        if gain[y,x]<=2.:break
        xys.append([int(x),int(y),float(gain[y,x]),float(src[y,x]),float(res[y,x]),float(a[y,x]),float(b[y,x])])
        gain[max(0,y-7):y+8,max(0,x-7):x+8]=0.
    record=dict(f=f,affected=int(mixed.sum()),worst=xys,visible=int(sel.sum()),
                high=float(np.max(high[sel],initial=0)),over_8=int(((high>low+8)&sel).sum()))
    if f in POINTS:
        x,y=POINTS[f]
        record['point']=[x,y,float(src[y,x]),float(res[y,x])]
    return record

def check(which,earlier):
    dest=OUT/'master_tests'/which
    prev=OUT/'master_tests'/earlier
    assert sha(dest/'skylight.py')==sha(HERE/'skylight.py')
    fn=previous(prev)
    exhibits=dest/'reference'
    exhibits.mkdir(exist_ok=True)
    tiles=[]
    for f,(x,y)in POINTS.items():
        orig=get(old(4,f))
        left=expose(fn,orig,f)
        right=expose(skylight.moon,orig,f)
        for name,img in [('A',left),('B',right)]:
            assert cv2.imwrite(str(exhibits/f'{name}{f:04}.png'),img)
        tiles.append(np.hstack([z[y-12:y+12,x-20:x+20]for z in (orig,left,right)]))
    cv2.imwrite(str(dest/'comparison.png'),cv2.resize(np.vstack(tiles),None,fx=4,fy=4,interpolation=0))
    with ThreadPoolExecutor(max_workers=2)as pool:
        samples=list(pool.map(count,range(1,250)))
    ranking=sorted([(r[2],item['f'],r)for item in samples for r in item['worst']],reverse=True)
    dump(dest/'edge.json',dict(earlier=sha(prev/'skylight.py'),now=sha(dest/'skylight.py'),series=samples,ranking=ranking[:100]))
    print('total',sum(it.get('visible',0)for it in samples),'open_sky_above_8',sum(it.get('over_8',0)for it in samples),'worst',ranking[:4])
    tiles=[]
    for _,f,(x,y,*args)in ranking[:18]:
        raw=get(old(4,f))
        current=skyplate.expose(raw,4,f,{})
        x=min(max(x,20),1260)
        y=min(max(y,12),708)
        tile=np.hstack([z[y-12:y+12,x-20:x+20]for z in (raw,current)])
        tiles.append(cv2.resize(tile,None,fx=4,fy=4,interpolation=0))
    if tiles:
        while len(tiles)%3:tiles.append(np.zeros_like(tiles[-1]))
        cv2.imwrite(str(dest/'peaks.png'),np.vstack([np.hstack(tiles[i:i+3])for i in range(0,len(tiles),3)]))

if __name__=='__main__':
    import skyplate
    check(*sys.argv[1:])
