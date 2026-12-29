"""支給v3/optical_diff.pyの同一領域・尺度を引き継ぐ。"""
from inspect07 import *
def luma(img):return img[:,:,0]*.2126+img[:,:,1]*.7152+img[:,:,2]*.0722
CONTROL={
    'panel':[148,161,180],
    'opaque':[148,161,175],
    'lining':[148,161,175],
    'smooth':[137,148,161],
    'bare':[148,161],
    'dark':[161,186,206],
    'cold':[342,359,420],
    'blank':[522,555]
}


def region(condition,n,trace):
    # 計器だけは、二次反射の衝突位置から先に測定範囲を決めておく。
    if condition=='panel':
        hit=np.array(next(row['panel'] for row in trace['reflections'] if row['frame']==n))
        q=(hit*[1280,720]).astype(int)
        return [*map(int,q.min(axis=0)-17),*map(int,q.max(axis=0)+18)]
    if condition=='cold':
        return [0,304,431,720]
    if condition=='blank':
        return [354,241,926,437]
    if n<=165:
        return [361,158,887,539]
    if n>=200:
        return [400,227,735,576]
    return [477,241,782,473]


def compare(a,b,rect):
    x,y,w,h=rect
    if a.shape!=b.shape or not (0<=x<w<=a.shape[1] and 0<=y<h<=a.shape[0] and min(w-x,h-y)>=8):
        raise ValueError(('比較画像または測定範囲',rect))
    diff=luma(a)-luma(b)
    # 低周波と点状の反射を区別するため、8pxの平均と個々の画素を併記。
    rw=(w-x)//8
    rh=(h-y)//8
    roi=diff[y:y+8*rh,x:x+8*rw]
    patch=roi.reshape(rh,8,rw,8).mean(axis=(1,3))
    rgb=(a[y:h,x:w].astype('f')-b[y:h,x:w]).mean(axis=(0,1))
    result=dict(mad=float(np.abs(roi).mean()),channel=rgb.tolist(),
                mean=float(roi.mean()),whole=float(np.abs(diff).mean()),peak8=float(np.abs(patch).max()),
                changed=int((np.abs(roi)>12.).sum()),above=int((roi>24.).sum()),
                bright8=float(patch.max()),dark8=float(patch.min()))
    return result


def test(folder,first='main'):
    a=read(MOTION/'optical.json')
    trace={'reflections':[dict(r,frame=r['frame']+40)for r in a['rays']]}
    result={};errors=[]
    for label in CONTROL:
        frames=sorted(int(p.stem)for p in (folder/label).glob('*.png'))
        assert set(CONTROL[label])<={f+40 for f in frames}
        result[label]=records=[]
        entries=[]
        for f in frames:
            n=f+40
            A=get(folder,f,first);B=get(folder,f,label)
            r=region(label,n,trace)
            rec=compare(np.asarray(A),np.asarray(B),r)
            record=dict(rec,frame=f,prior=n,roi=r,paired_baseline=n in CONTROL[label])
            records.append(record)
            if n in CONTROL[label]:
                if label=='panel'and (rec['above']<40 or rec['bright8']<22 or rec['mean']<1):errors.append((f,label))
                if label=='cold'and (rec['above']<270 or rec['bright8']<38):errors.append((f,label))
                if label=='blank'and (rec['above']<2400 or rec['bright8']<58):errors.append((f,label))
                if label=='dark'and rec['changed']<200:errors.append((f,label))
                if label=='smooth'and (rec['changed']<450 or rec['peak8']<12):errors.append((f,label))
                if label=='bare'and (rec['changed']<120 or rec['peak8']<5):errors.append((f,label))
                if label=='opaque'and (rec['peak8']<2 or rec['mad']<.2):errors.append((f,label))
                if label=='lining'and (rec['bright8']<2 or rec['mean']<.5):errors.append((f,label))
            if label=='cold'and f<301:r=[0,0,1280,720]
            delta=np.abs(np.asarray(A.crop(r),float)-np.asarray(B.crop(r),float))
            entries.extend([(f'{f}   main   {r}',A.crop(r)),(label,B.crop(r)),(f'4x   8px {rec["bright8"]:+.2f} / {rec["dark8"]:+.2f}',Image.fromarray(np.minimum(delta*4,255).astype('uint8')))])
        for i in range(0,len(entries),12):sheet(folder/f'qa/optical_{label}_{i//12+1}.png','寄与の分離｜同じ露光時刻とレンズ。差は絶対値×4',entries[i:i+12],3,(500,284))
        print(label,[(p['frame'],round(p['bright8'],3),round(p['mad'],3))for p in records if p['paired_baseline']])
    print('旧実績との比較で再確認する時刻',errors)
    dump(folder/'qa/contributions.json',dict(control=CONTROL,results=result,investigate=errors,ray_table=trace,prior=sha(V3/'optical_diff.py')))
if __name__=='__main__':test(CACHE/sys.argv[1])

