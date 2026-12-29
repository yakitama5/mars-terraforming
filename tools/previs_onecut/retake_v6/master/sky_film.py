"""全編で空の暗線の候補を抽出。実際の現像には補間を使っていないことも確認。"""
from timeline import *
from gates import book
import numpy as np
import stock


def frame_strip(a, b, c, rect, f):
    x, y, dx, dy, *_ = rect
    width,height=176,100
    i=max(0,min(a.shape[1]-width,x+dx//2-width//2))
    j=max(0,min(a.shape[0]-height,y+dy//2-height//2))
    row=np.hstack([p[j:j+height,i:i+width] for p in (a,b,c)])
    line=np.zeros((height+21,width*3,3),dtype='uint8')
    line[21:]=row
    cv2.putText(line,f"F{f}  ({x}, {y})               film                              H.264",
                (5,15),cv2.FONT_HERSHEY_SIMPLEX,.41,(200,200,200),1,cv2.LINE_AA)
    return line


def verify(stage,index):
    cv2.setNumThreads(1)
    root=book(stage,index)
    receipts=read(root/'frames.json')
    target=root/'sky'
    target.mkdir(exist_ok=True)
    found={}
    images=[]
    visited=0
    for item in read(root/'order.json'):
        f=item['frame']
        if item['scene']!=2 or not item['rendered']:continue
        visited+=1
        p=BASE/item['input']
        assert sha(p)==item['input_hash']
        src=get(p)
        if 'lighting_overlap' in item:
            import grass_exit
            src,_=grass_exit.take(f,p,src)
        restored,areas=stock.clear_sky.recover(src,f)
        assert areas==item.get('sky_marks',[])
        if not areas:continue
        assert f<521 or f>=576
        g=item['G']
        video=get(root/'decoded'/f'{g:04}.png')
        assert hashlib.sha256(video).hexdigest()==receipts[g-1]['rgb']
        before=src
        after=get(root/'plates'/f'{g:04}.png')
        assert np.array_equal(after,stock.finish(src,2,f,clear=False))
        diff=cv2.absdiff(after,before)
        found[f]=dict(g=g,areas=areas,changed=int(np.any(diff,axis=2).sum()),peak=int(diff.max()))
        for box in areas:images.append(frame_strip(before,after,video,box,f))
    assert visited==351
    for offset in range(0,len(images),9):
        assert cv2.imwrite(str(target/f'view-{offset//9+1:02}.png'),np.vstack(images[offset:offset+9]))
    dump(target/'receipt.json',dict(script=sha(Path(__file__)),examined=visited,affected=found,
         areas=len(images),stream=sha(root/'frames.json'),program=sha(HERE/'clear_sky.py')))
    print('SKY',visited,len(found),len(images),flush=True)


if __name__=='__main__':verify(*sys.argv[1:])
