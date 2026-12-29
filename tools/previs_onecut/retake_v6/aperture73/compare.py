"""比較は表示輝度。検品用の矩形を合成には渡さない。"""
import launch as l
from launch import cv2,np
dst=l.OUT/'aperture73/lens'
sheet=[]
for f in (265,419,442,481,503,527,595):
    prev=l.get(l.OUT/f'director/plume04/after/{f+1933}.png')
    now=l.get(dst/f'{f}.png')
    sheet.append(np.hstack([cv2.resize(i,(240,135),interpolation=cv2.INTER_AREA) for i in (prev,now)]))
    diff=cv2.absdiff(prev,now)
    print(f,'MAE',round(diff.mean(),3),'peak',diff.max())
    for k,x,y,w,h in [(527,684,412,26,25),(503,457,426,70,50),(595,658,393,55,50),
                      (442,1135,325,91,31),(265,796,516,3,5)]:
        if f==k:
            patch=np.s_[y:y+h,x:x+w]
            print('ROI',x,y,'MAE',round(diff[patch].mean(),3),'peak',diff[patch].max())
            for i in (prev,now):
                light=(i@[.0722,.7152,.2126]).astype('f')
                print('median gap',round(float((cv2.medianBlur(light,5)-light)[patch].max()),2))
    if f==527:
        print('white fraction',[(i[550:,495:695].min(axis=2)>=248).mean()for i in (prev,now)])
assert cv2.imwrite(str(dst/'look.png'),np.vstack(sheet))
patches=[]
for f,x,y in [(419,0,238),(442,620,475),(503,80,300),(527,140,464)]:
    prev=l.get(l.OUT/f'director/plume04/after/{f+1933}.png')
    now=l.get(dst/f'{f}.png')
    patches.append(np.hstack([i[y:y+244,x:x+320] for i in (prev,now)]))
assert cv2.imwrite(str(dst/'detail.png'),np.vstack(patches))
