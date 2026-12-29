"""moon03の観察位置で谷の空を追う。旧原板・新原板・新動画の復号を分離。"""
import cv2
import numpy as np
import anchor as a
from timeline import dump, sha


def main():
    cv2.setNumThreads(1)
    root=a.ROOT
    frames,decoded,comparison,rows=[],[],[],[]
    cap=cv2.VideoCapture(str(root/'compare.mp4'),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    assert cap.set(cv2.CAP_PROP_POS_FRAMES,1171-1085)
    for g in range(1171,1187):
        x=[592,576,559,541,522,501,480,458,434,407,380,352,321,289,255,219][g-1171]
        y=[304,312,322,332,342,352,364,375,387,400,412,425,438,451,465,479][g-1171]
        prev=cv2.imread(str(root.parent/'moon24c/plates'/f'{g}.png'))
        image=cv2.imread(str(root/'plates'/f'{g}.png'))
        ok,frame=cap.read()
        assert ok
        mp=frame[:,640:]
        def crop(img):
            return img[y-60:y+68,x-144:x+144].copy()
        comparison.append(np.hstack([crop(prev),crop(image),crop(cv2.absdiff(image,prev))]))
        frames.append(cv2.putText(crop(image),str(g),(6,16),0,.5,(0,193,255)))
        decoded.append(mp[y//2-32:y//2+32,x//2-72:x//2+72])
        rows.append(dict(G=g,x=x,y=y,
            prior=prev[y,x-11:x+11,1].mean(),current=image[y,x-11:x+11,1].mean(),
            right=image[y,1090:1112,1].mean(),decoded=mp[y//2,x//2-5:x//2+6,1].mean()))
        if g==1178:
            rows[-1]['detail']=[dict(y=j,prior=prev[j,432:477,1].mean(),
                current=image[j,432:477,1].mean(),right=image[j,1090:1135,1].mean())
                for j in (375,381,385)]
    cap.release()
    for name,imgs,n in [('band',frames,4),('bandmp',decoded,4),('before-after',comparison,2)]:
        assert cv2.imwrite(str(root/(name+'.png')),np.vstack([np.hstack(imgs[i:i+n]) for i in range(0,16,n)]))
    # クリーンな空を原板から独立に検査。仰角が高いほど暗くなる。
    z=np.linspace(0.,.3,3001,dtype='f')[None,:]
    peak=max(float(np.diff(a.twilight(f,z),axis=1).max()) for f in range(32,112))
    assert peak<1.e-5
    print(rows[7],peak,[(n,min(r[n] for r in rows),max(r[n] for r in rows))
            for n in ('prior','current','decoded')])
    dump(root/'band.json',dict(reference='moon03',movie=sha(root/'compare.mp4'),
         peak_upward_difference=peak,measurements=rows))


if __name__=='__main__':
    main()
