"""前作本番末尾の測定票を区別して照合。試写のカメラ検査と同じ方法で接続。"""
from join04 import *

def boundary(take):
    qa=take/'qa'
    old=prior(take)
    A=read(old/'frames/0300.json')
    B=read(take/'frames/0000.json')
    assert A['camera']['stage']==1056 and B['camera']['frame']==0
    for k,v in A['camera'].items():
        if k not in ('frame','time_s','relative_frame','camera','stage'):assert v==B['camera'][k],k
    # 前作の720pだけに含まれる月面透過の測定票を保存。全ての入力項目を同値比較。
    report=A['sky']['transmission']
    assert report['rays']==2212 and report['opaque']==0
    assert {k:v for k,v in A['sky'].items() if k!='transmission'}==B['sky']
    dump(qa/'previous_lunar_measurement.json',report)
    for k in ('sea','grain','samples','min_samples','threshold'):assert A[k]==B[k],k
    src=image(old,300)
    dest=image(take,0)
    record=stats(src,dest)
    assert record['mae']<.12
    sheet(qa/'equal.png','G1416　同一カメラの共通露光　原画と差分、収録開始位置',
        [('S3 F300',src),('S4 F0',dest),('Absolute difference x24',delta_image(src,dest,24)),('S4 F1',image(take,1))])
    rows=[]
    for f in range(-15,58):
        folder,n=(old,f+300)if f<=0 else(take,f)
        row=dict(f=f,G=f+1416)
        for group in ('frames','decoded'):
            img=image(folder,n,group)
            row[group]=silver(img,f)
        if f>=0:
            row['approved']=silver(image(STILL,f),f)
            row['current']=silver(image(take,f),f)
            info=read(take/f'frames/{f:04}.json')
            row.update(weight=info.get('exterior_weight',int(f<=16)),open=info.get('fully_open',int(f<=16)),path=info['path'])
        rows.append(row)
    times=np.arange(-15,58)
    series=lambda key,item:np.array([row.get(key,{}).get(item,np.nan)for row in rows])
    panels=[(u,{k:series(k,u)for k in ('frames','decoded','approved')})for u in ('mean','p95','whole')]
    panels.append(('0-1',{k:np.array([row.get(k,np.nan)for row in rows])for k in ('weight','open')}))
    plot(qa/'lunar_entry.png','月光帯と室内光　月軸の左右22px・水平線下24〜124pxを出力に換算　F0は前作終端',times,panels,[0,1,16,17,56,57])
    data=dict(phase_same=True,origin=record,previous=sha(old/'frames/0300.png'),current=sha(take/'frames/0000.png'),rows=rows)
    for group in ('frames','decoded'):
        seq=[(old,n)for n in range(286,301)]+[(take,n)for n in range(1,16)]
        images=[image(p,n,group)for p,n in seq]
        for j in (0,1):
            sheet(qa/f'edge_{group}_{j+1}.png','接続15＋15コマ　共通F0を挿入せず等間隔　'+group,
                  [(f'G{i+1402}    S{j+3} F{seq[i][1]}',images[i])for i in range(15*j,15*j+15)],3,(448,252))
        data[group]=[stats(images[i],images[i-1])for i in range(1,30)]
    dump(qa/'reflection.json',data)
    print('F0',record,rows[15]['frames'],rows[16]['frames'],flush=True)
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    continuity(take)
    boundary(take)

