"""塔頂を通過する前後の光源の持続を、同露光の旧原板で検査する。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'director'))
from launch import *
from flicker import flicker
from preview import dub
import subprocess

def test(name):
    assert name.isidentifier() and name.startswith('tower')
    target=OUT/'plume27'/name
    more=np.load(OUT/'tripo26/manifolds.npy',mmap_mode='r')
    target.mkdir(exist_ok=True,parents=True)
    first=LAST_NEW+1
    last=CURTAIN-1-cut.SHIFT
    summary=[]
    sides=[[],[]]
    for a in range(first,last+1):
        orig,x,y,r,s=process(None,None,a,True,True,more)
        assert r['screen_G']==cut.frame(5,a) and s['foreground']is None
        assert np.array_equal(x,get(orig))
        views=cv2.hconcat((x,y))
        pair_path=target/f'{a:04}.png'
        if pair_path.exists():assert np.array_equal(cv2.imread(str(pair_path)),views)
        else:write(pair_path,views)
        signals=[]
        for dest,img in zip(sides,(x,y)):
            q=img[100:,345:1000,:].astype('f')/255.
            v,w,u=cv2.split(q)
            tint=(u>v)&(u>w)&(w>.46)
            peak=(np.min(q,2)>.875)
            value=stock.LIGHT[img[100:,345:1000,:]]
            signals.append(dict(warm=int(tint.sum()),near_white=int(peak.sum()),red=float(value[:,:,2].mean()),
                                light=float(value.mean()),mean_blue=float(value[:,:,0].mean())))
            z=cv2.resize(img,(320,180),interpolation=cv2.INTER_AREA)
            dest.append(cv2.cvtColor(z,cv2.COLOR_BGR2GRAY))
        summary.append(dict(frame=a,G=r['screen_G'],physical=r['frame'],s=s,source=sha(orig),
                      result=sha(target/f'{a:04}.png'),comparison=signals))
    pulse=[]
    for side in sides:
        comp=flicker(np.asarray(side))
        pulse.append({k:comp[k]['worst']for k in ('period2','period3')})
    print(first,last,pulse)
    dump(target/'light.json',dict(shots=summary,pulse=pulse,code=sha(Path(__file__)),
              engine=sha(SRC/'plume27/transport.cpp'),volume=sha(SRC/'plume27/volume.py')))
    dst=target/'check.mp4'
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-framerate','30',
            '-start_number',str(first),'-i',str(target/'%04d.png'),'-frames:v',str(len(summary)),
            '-vf','scale=1708:480:flags=lanczos:out_color_matrix=bt709,setsar=1280/1281:max=10000',
            '-c:v','libx264','-pix_fmt','yuv420p','-threads','3','-crf','12',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1',str(dst)],check=True)
    dump(target/'dub.json',dub(dst,target/'review.mp4',summary[0]['G']-1,len(summary)))

if __name__=='__main__':test(sys.argv[1])
