"""右中指の溝に直交する明度と色。大域勾配に隠れる急変を見落とさない。"""
from timeline import *
from crease import crease
import numpy as np

def profile(img):
    # 斜めの辺を基準にずらし、皮膚の小さな斑点とコマごとのノイズをならす。
    rows=[]
    for y in range(310,376):
        x=round(318+.81*(y-310))
        rows.append(img[y,x-36:x+37,::-1].astype(float))
    line=np.mean(rows,axis=0)
    return dict(crease=crease(img[:,:,1]),cross_rgb=line.tolist(),
                center4=(line[40]-line[32]).tolist(),center12=(line[48]-line[24]).tolist(),
                peak=np.abs(np.diff(line[30:43],axis=0)).max(0).tolist())

def report(name):
    root=OUT/'scene04'/name
    records={}
    plates=[]
    for code in ('lift','noIvory','west','raised','wideRoom','raisedFill','normal','albedo','flat','matte','unshadowed','wide','offset'):
        src=root/code/'0307.png'
        if not src.with_suffix('.json').is_file():continue
        tag=read(src.with_suffix('.json'))
        assert sha(src)==tag['sha256']
        image=get(src)
        assert image.shape==(720,1280,3)
        records[code]=p=profile(image)
        p['source']=sha(src)
        a=p['crease']
        print(code,*np.round([a['mean_diff'],p['center4'][1],p['center12'][1],p['peak'][1]],2))
        bar=np.full((27,254,3),19,'uint8')
        cv2.putText(bar,code,(6,20),cv2.FONT_HERSHEY_SIMPLEX,.65,(206,220,227),1,cv2.LINE_AA)
        plates.append(np.vstack([bar,image[172:427,198:452]]))
    if not records:return
    d=OUT/'master_tests'/('hands_'+name)
    d.mkdir(exist_ok=True)
    dump(d/'profiles.json',records)
    full=4*((len(plates)+3)//4)
    plates.extend([np.zeros_like(plates[0])]*(full-len(plates)))
    assert cv2.imwrite(str(d/'cross.png'),np.vstack([np.hstack(plates[i:i+4])for i in range(0,full,4)]))

if __name__=='__main__':report(sys.argv[1])
