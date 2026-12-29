"""固定領域の光量と煙の周波数。カメラの移動や実際の噴射も含むため画像を添える。"""
from timeline import *
from gates import book
from roll import class_name
from pulse_stats import pulse_stats
import numpy as np

AREAS=[
    ('apron',322,422,[(403,568,32,32),(418,569,32,32),(398,579,32,32),(286,588,521,119)]),
    ('crest',435,532,[(830,270,450,135),(870,327,60,44),(979,426,52,34),(830,270,450,378)]),
    ('veil',697,747,[(160,100,960,520),(840,300,290,260)])
]

def readout(stage,idx):
    root=book(stage,idx)
    take=read(root/'shoot.json')['table']['5'][stage]
    src=OUT/'scene05'/class_name(5,stage,take)/'frames'
    report={}
    for f in range(17,748):
        info=read(src/f'{f:04}.json')
        def hop(a,b):
            k=max(0.,min(1.,(f-a)/(b-a)))
            return k**3*(10.+k*(-15.+6.*k))
        w=hop(135,231)*(1-hop(576,686))
        n,rate,count=info['volume']
        assert n==8 and abs(rate-(.35+.43*w))<1e-6 and count==88-round(32*w),(f,info['volume'])
        assert info['frame']==f and info['shutter']==.5
    dest=root/'steam'
    dest.mkdir(exist_ok=True)
    for name,start,end,boxes in AREAS:
        rows=[]
        def load(f):
            im=get(root/'decoded'/f'{number(5,f):04}.png')
            return cv2.resize(im,(1280,720),interpolation=cv2.INTER_LINEAR)if stage=='B'else im
        for f in range(start,end+1):
            im=load(f)
            y=im.astype('f')@np.array([.0722,.7152,.2126],'f')
            light=[float(y[j:j+h,i:i+w].mean())for i,j,w,h in boxes]
            if name=='crest':
                a,b,c=[cv2.GaussianBlur(y[270:405,830:],(0,0),s)for s in (3.15,13.5,42.)]
                light.extend([float((a-b).std()),float((b-c).std())])
            rows.append(light)
        results=pulse_stats(np.arange(start,end+1),np.asarray(rows))
        fields=[]
        for k,(i,j,w,h)in enumerate(boxes):
            pick=results[k]['top'][0]
            f=pick['t']
            a=max(0,min(i+w//2-240,800))
            b=max(0,min(j+h//2-125,470))
            strip=[]
            for t in [f-1,f,f+1]:
                patch=load(t)[b:b+250,a:a+480].copy()
                cv2.rectangle(patch,(i-a,j-b),(i-a+w,j-b+h),(110,221,231),1)
                cv2.putText(patch,f'F{t}   {rows[t-start][k]:.2f}',(8,23),cv2.FONT_HERSHEY_SIMPLEX,.56,(199,255,255),1,cv2.LINE_AA)
                strip.append(patch)
            fields.append(np.hstack(strip))
        assert cv2.imwrite(str(dest/(name+'.png')),np.vstack(fields))
        report[name]=dict(start=start,end=end,boxes=boxes,levels=rows,changes=results)
        print(name,[(round(s['max'],2),s['top'][0]['t'])for s in results])
    dump(dest/'result.json',dict(integration_exposures=731,source=sha(root/'frames.json'),regions=report))
if __name__=='__main__':readout(*sys.argv[1:])
