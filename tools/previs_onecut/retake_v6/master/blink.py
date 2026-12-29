"""復号後の前後2枚から外れる一瞬の輝度・色を抽出。意図した閃光や細い通過物も審査から外さない。"""
from timeline import *
from gates import book
from flash import flash,selftest
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from collections import deque


def audit(which,n):
    cv2.setNumThreads(1)
    selftest()
    full=which in ('B','C')
    if full:
        root=book(which,n)
        folder=root/'decoded'
        rows=read(root/'frames.json')
        assert [r['G']for r in rows]==list(range(1,N+1))
    else:
        root=OUT/f'scene{int(which):02}'/n
        folder=root/'frames'
        rows=[dict(G=int(p.stem),scene=int(which),frame=int(p.stem))for p in sorted(folder.glob('[0-9]'*4+'.png'))]
    by={r['G']:r for r in rows}
    dest=root/'blink'
    dest.mkdir(exist_ok=True)
    def get_frame(g):
        p=folder/f'{g:04}.png'
        a=get(p)
        if full:assert hashlib.sha256(a).hexdigest()==by[g]['rgb']
        else:assert sha(p)==read(p.with_suffix('.json'))['sha256']
        return a
    def triplets():
        w=deque(maxlen=3)
        for g in by:
            if w and w[-1][0]+1!=g:w.clear()
            w.append((g,cv2.resize(get_frame(g),(426,240),interpolation=cv2.INTER_AREA)))
            if len(w)==3:yield g-1,[a for _,a in w]
    def compare(pair):
        g,images=pair
        r=by[g]
        return dict(G=g,scene=r['scene'],frame=r['frame'],**flash(*images))
    with ThreadPoolExecutor(3)as pool:
        results=list(pool.map(compare,triplets(),buffersize=7))
    assert results and (not full or len(results)==N-2)
    selected={}
    for s in sorted(set(r['scene']for r in results)):
        candidates=sorted((r for r in results if r['scene']==s),key=lambda r:r['score'],reverse=True)
        trip=[]
        for r in candidates:
            g=r['G']
            if any(abs(g-k)<4 for k in selected.get(s,[])):continue
            selected.setdefault(s,[]).append(g)
            row=[]
            x,y=r['xy']
            for i in (g-1,g,g+1):
                rgb=get_frame(i)
                h,w=rgb.shape[:2]
                ix=min(max(0,round((x+.5)*w/426)-172),w-344)
                iy=min(max(0,round((y+.5)*h/240)-95),h-190)
                label=np.full((26,344,3),22,'uint8')
                cv2.putText(label,f'{i}  x{ix} y{iy}'+(f"  /  {r['score']:.1f}"if i==g else ''),
                        (6,18),cv2.FONT_HERSHEY_SIMPLEX,.49,(182,222,246),1,cv2.LINE_AA)
                row.append(np.vstack([label,rgb[iy:iy+190,ix:ix+344]]))
            trip.append(np.hstack(row))
            if len(trip)==6:break
        assert cv2.imwrite(str(dest/f'scene{s:02}.png'),np.vstack(trip))
        print('S',s,'max',[(r['G'],round(r['score'],1))for r in candidates[:3]],flush=True)
    dump(dest/'results.json',dict(test=sha(HERE/'flash.py'),script=sha(Path(__file__)),
         selected=selected,summary=results,screen=[426,240],
         source=sha(root/'frames.json')if full else n))

if __name__=='__main__':audit(*sys.argv[1:])
