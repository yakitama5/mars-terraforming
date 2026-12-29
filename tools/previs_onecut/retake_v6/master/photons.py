"""同時刻・同画角の素材に大気の処理だけを加えた資料。後の全編色合わせと分離する。"""
from timeline import *
from stock import finish
from finder import contact
import skyplate as air
import numpy as np
import shutil

MOTIFS=[(1,198),(1,215),(1,299),(1,345),(1,360),(2,1),(2,36),(3,106),(3,126),(3,175),(3,213),
        (3,260),(3,300),(4,1),(4,120),(7,356),(7,394),(7,453),(7,483),(7,524)]

def compare(name):
    dst=OUT/'master_tests'/name
    dst.mkdir(exist_ok=True,parents=True)
    for k in ['stock','skyplate','photons','clouds','skylight','detach','vapour','blocker','sight_room','sky_test']:
        shutil.copy2(HERE/(k+'.py'),dst/(k+'.py'))
    shutil.copy2(HERE/'scatter.cpp',dst/'scatter.cpp')
    shutil.copy2(HERE/'aperture.cpp',dst/'aperture.cpp')
    report=[]; tiles=[]; zoom=[]
    for s,f in MOTIFS+[(2,76),(2,96),(2,108),(2,124),(2,154),(4,74),(4,220),(4,240),(7,541),(7,557)]:
        p=old(s,f)
        code=f'{s:02}-{f:04}'
        log=dict(s=s,f=f,source_plate=p,sha=sha(p))
        a=get(p)
        b=air.expose(a,s,f,log)
        c=finish(a,s,f)
        lab=['raw','air','print']
        for label,img in zip(lab,[a,b,c]):
            path=dst/f'{code}-{label}.png'
            assert cv2.imwrite(str(path),img)
            tiles.append((code+'  '+label,path))
        if (s,f)in [(1,345),(2,1),(7,483),(3,175),(3,260),(4,120)]:
            x,y=log['center_px']
            rr=log['radius_px']
            y+=rr if log['kind']=='moon' else -rr
            x,y=round(x),round(y)
            half=96
            crops=[img[y-13:y+43,x-half:x+half] for img in (a,b,c)]
            zone=cv2.resize(np.hstack(crops),None,fx=2.,fy=2.,interpolation=cv2.INTER_NEAREST)
            zoom.append(zone)
            def profile(img):
                row=img[y-12:y+18,x-4:x+5,::-1]@np.array([.2126,.7152,.0722])
                return np.round(row.mean(1),3).tolist()
            log['ramp']=dict(x=x,start=y-12,rows=dict(zip(lab,map(profile,[a,b,c]))))
        log['metrics']=air.kit.compare(a[:,:,::-1],b[:,:,::-1])
        report.append(log)
    for i in range(0,len(tiles),15):
        contact(dst/f'light_{1+i//15}.jpg',tiles[i:i+15],3,407)
    assert cv2.imwrite(str(dst/'limbs.png'),np.vstack(zoom))
    dump(dst/'light.json',report)
    print('VERIFIED',name,len(report),len(zoom),flush=True)

if __name__=='__main__':compare(sys.argv[1])
