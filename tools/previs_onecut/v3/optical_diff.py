"""同じ原画の1要素だけを消し、装具、計器像、噴流と題字の寄与を再測定する。"""
import json
import sys
import numpy as np
from compare_entry import frame,luma
from release import digest,read
from pickup import logs
from run import OUT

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


def test(folder,subset=None):
    version=folder.name.removeprefix('s07k')
    if not version.isdecimal():
        raise ValueError('審査用の撮影名を確認')
    trace=read(folder/'optical_path.json')
    a=read(folder/'settings.json')
    result={}
    errors=[]
    for label in subset or CONTROL:
        numbers=CONTROL[label]
        other=folder.parent/f's07_{label}{version}'
        b=read(other/'settings.json')
        if (a['mode']!='keys' or b['mode']!='inspect' or a['size']!=[1280,720] or
                any(a[k]!=b[k] for k in ('source','scripts','dependencies','size','profile','fps','shutter'))):
            raise ValueError('撮影の版違い')
        paths=[other/f'{n:04}.png' for n in numbers]
        logs(other,paths)
        records=result[label]=[]
        for n,path in zip(numbers,paths):
            src=folder/path.name
            selection=region(label,n,trace)
            record=compare(frame(src),frame(path),selection)
            pair=[digest(p) for p in (src,path)]
            if pair!=[read(p.with_suffix('.json'))['sha256'] for p in (src,path)]:
                raise ValueError('比較原画の差し替え')
            record.update(frame=n,window=selection,sha256=pair)
            records.append(record)
            if label=='panel' and (record['above']<40 or record['bright8']<22. or record['mean']<1.):
                errors.append([n,'計器'])
            if label=='cold' and (record['above']<270 or record['bright8']<38.):
                errors.append([n,'噴流'])
            if label=='blank' and (record['above']<2400 or record['bright8']<58.):
                errors.append([n,'文字'])
            if label=='dark' and record['changed']<200:
                errors.append([n,'船内光'])
            if label=='smooth' and (record['changed']<450 or record['peak8']<12.):
                errors.append([n,'金面の微細な擦れと粗さ'])
            if label=='bare' and (record['peak8']<5. or record['changed']<120):
                errors.append([n,'薄膜'])
            if label=='opaque' and (record['peak8']<2. or record['mad']<.2):
                errors.append([n,'ガラス層'])
            if label=='lining' and (record['bright8']<2. or record['mean']<.5):
                errors.append([n,'内張りと計器の戻り光'])
            print(label,n,*(round(record[k],3) for k in ('mad','mean','whole','bright8','dark8','changed','above')))
    proof=dict(measurements=result,errors=errors,verdict='FAIL' if errors else 'PASS')
    if subset is None:
        (folder/'contributions.json').write_text(json.dumps(proof,ensure_ascii=False,allow_nan=False,indent=2))
    if errors:
        raise ValueError(errors)
    return proof


if __name__=='__main__':
    test(OUT/sys.argv[1],sys.argv[2:] or None)
