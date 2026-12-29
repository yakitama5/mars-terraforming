"""雲を描き直した窓の端と棚先。原画、現像後、720p動画の同じ位置を測る。"""
from timeline import *
import numpy as np
from gates import book
from negative import fresh,foreground
from stock import finish
from edge_test import sharp

SAMPLES={120:[(369,160)],136:[(355,164)],137:[(354,164)],138:[(352,164),(256,275)]}


def readout(name,index=None):
    folder=book(name,index) if index else OUT/'scene04'/name
    dest=folder/'window'
    dest.mkdir(exist_ok=True)
    if index:
        assert name=='C'
        order=read(folder/'order.json')
        movie=folder/SILENT.name
        src=cv2.VideoCapture(str(movie))
        assert src.isOpened() and int(src.get(cv2.CAP_PROP_FRAME_COUNT))==3600
    rows=[]
    displays=[]
    for f,xy in SAMPLES.items():
        if index:
            g=number(4,f)
            row=order[g-1]
            assert row['G']==g and row['frame']==f and row['scene']==4
            file=BASE/row['input']
            frame=get(file)
            assert sha(file)==row['input_hash']
            post=folder/f'plates/{g:04}.png'
            assert sha(post)==row['source']
            assert src.set(cv2.CAP_PROP_POS_FRAMES,g-1)
            ok,decode=src.read()
            assert ok and src.get(cv2.CAP_PROP_POS_FRAMES)==g
            group=[('negative',frame),('grade',get(post)),('H264',decode)]
        else:
            file,meta=fresh(folder,4,f,False)
            frame=get(file)
            group=[('negative',frame),('grade',finish(frame,4,f,actor=foreground(file,f)))]
        for x,y in xy:
            crops=[]
            for label,im in group:
                block=im[y-20:y+21,x-38:x+39]
                patch=cv2.resize(block,(77*5,41*5),interpolation=cv2.INTER_NEAREST)
                banner=np.full((24,patch.shape[1],3),23,np.uint8)
                cv2.putText(banner,f'F{f}  ({x},{y})   {label}',(4,18),cv2.FONT_HERSHEY_SIMPLEX,.47,(212,212,211),1,cv2.LINE_AA)
                crops.append(np.vstack([banner,patch]))
                tone,edge=sharp(block)
                rows.append(dict(f=f,x=x,y=y,stage=label,source=sha(file),level=float(tone[20,38]),
                              isolated=float(edge[20,38]),horizontal=tone[20,36:41].tolist(),vertical=tone[18:23,38].tolist()))
            displays.append(np.hstack(crops))
            print(f,x,[round(p['level'],1)for p in rows[-len(group):]],[round(p['isolated'],1)for p in rows[-len(group):]])
    assert cv2.imwrite(str(dest/'edges.png'),np.vstack(displays))
    dump(dest/'edges.json',rows)
    if index:src.release()


if __name__=='__main__':readout(*sys.argv[1:])
