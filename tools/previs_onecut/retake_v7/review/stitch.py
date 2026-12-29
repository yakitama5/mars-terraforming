"""金の刺繍を両版の上映画素から測る。基準面への投影は検査画像のみに用いる。"""
import cv2
import numpy as np
from media import OUT, OLD, tl, watch, edit
import grade


FLAG='tripo_node_01a28cb8'
# 旗布上の3 mm刻み。金の星と環の外側を含めて両版・全時刻で固定。
X,Y=np.meshgrid(np.arange(210),np.arange(176))
XZ=np.stack((.651+(X-104.5)*.003,1.973-(Y-87.5)*.003),axis=-1)
PICKS=(180,215,247,273,310,343)


def sample(im,rec):
    cam=rec['camera']
    m=np.linalg.inv(np.array(cam['camera_world'])) @ rec['body']['geometry'][FLAG]['world']
    xyz=m[:3,3]+XZ @ m[:3,[0,2]].T
    coords=[639.5,359.5]-xyz[:,:,:2]*[1.,-1.]/xyz[:,:,2:3]*cam['lens_mm']*1280/36
    patch=cv2.remap(im,coords.astype('f'),None,cv2.INTER_LINEAR)
    # lunar/quality.py と同じ色判定。形、明るさ、ブラー、符号化の影響をすべて含む。
    b,g,r=patch.transpose(2,0,1).astype('f')
    mask=(r>1.42*b)&(g>1.13*b)&(r>110)&(r<1.55*np.maximum(1,g))
    assert 3500<mask.sum()<9000
    stars=[]
    for u,v in ((58,48),(151,131)):
        dot=mask&((X-u)**2+(Y-v)**2<24**2)
        assert 80<dot.sum()<1500
        stars.append([X[dot].mean(),Y[dot].mean()])
    # 見かけの並進だけ除く。回転や伸縮は測定したいので補正しない。
    t=np.eye(2,3,dtype='f')
    t[:,2]=[104.5,87.5]-np.mean(stars,axis=0)
    aligned=cv2.warpAffine(mask.astype('f'),t,(210,176))
    delta=np.subtract(*stars)
    stats=dict(camera_from_flag=m[:3,[0,2,3]].tolist(),lens_mm=cam['lens_mm'],
               offset=t[:,2].tolist(),area=int(mask.sum()),span=float(np.linalg.norm(delta)),
               angle=float(np.degrees(np.arctan2(*delta))))
    return patch,aligned,stats


def delta(a,b):
    return np.sum(np.abs(a-b),axis=(1,2))/np.sum(np.maximum(a,b),axis=(1,2))


def p95(arr):
    return round(float(np.percentile(arr,95)),6)


def measure(frames,prefix):
    aligned,tiles,rows=[],[],[]
    for f,g,im,rec in frames:
        patch,bits,stat=sample(im,rec)
        rows.append(dict(F=f,G=g,**stat))
        aligned.append(bits)
        if f in PICKS:
            tile=np.full((212,446,3),[26,22,19],'u1')
            tile[29:205,8:218]=patch
            tile[29:205,228:438]=np.uint8(255*bits[:,:,None])
            cv2.putText(tile,f'{prefix}  G{g}    F{f}',(8,20),cv2.FONT_HERSHEY_SIMPLEX,
                        .51,(175,211,242),1,cv2.LINE_AA)
            tiles.append(tile)
    masks=np.asarray(aligned)
    changes=delta(masks[1:],masks[:-1])
    ref=delta(masks,np.median(masks,axis=0))
    for row,d,m in zip(rows,[None,*changes],ref,strict=True):
        row.update(change=round(float(d),6) if d is not None else None,to_median=round(float(m),6))
    summary=dict(count=len(rows),p95_between=p95(changes),p95_to_median=p95(ref),
                 peak={k:rows[int(np.argmax(changes))+1][k] for k in ('F','G','change')},
                 star_span_std=float(np.std([x['span'] for x in rows])),
                 star_angle_std_deg=float(np.std([x['angle'] for x in rows])))
    return summary,rows,np.vstack(tiles)


def compare(root,rows,output):
    def frames(new):
        for f in range(180,344):
            g=f+2280 if new else f+2536
            folder=root if new else edit.PREVIOUS
            row=(rows if new else edit.ORIGIN)[g-1]
            image=tl.get(folder/'decoded'/edit.file_code(g))
            assert row['G']==g and row['frame']==f and row['rgb']==watch.digest(image.tobytes())
            if new:
                raw=grade.index(grade.TABLE[g])[g]
                path=(edit.BASE/raw['raw']).with_suffix('.json')
                assert tl.sha(path)==raw['record'] and row['negative_sha']==raw['sha256']
            else:
                assert row['source_frame']==f
                path=OLD/'scene06/suit54B/frames'/f'{f:04}.json'
            rec=tl.read(path)
            assert rec['frame']==f
            yield f,g,image,rec
    prior,a,left=measure(frames(False),'V6')
    current,b,right=measure(frames(True),'V7')
    assert current['count']==prior['count']==164
    assert cv2.imwrite(str(output),np.hstack([left,right]))
    return dict(summary=dict(v6=prior,v7=current),v6=a,v7=b)
