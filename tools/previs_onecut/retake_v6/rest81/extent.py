"""支持部の実投影でマスクの中抜けを検査。旧テストの字形、カメラ、頂点番号を対応付ける。"""
import json
import numpy as np
import cv2
from front import surfaces,root,check

def examine(name):
    data=np.load(root/(name+'.npz'))
    f=data['focal']
    p=data['frames'][1]
    u,v,z=p.T
    pix=np.stack(((640-850-u*f/z)*4,(360-300+v*f/z)*4,-z),axis=1)
    abc=data['face']
    depth,t,b=surfaces(pix,abc,560,560)
    use=t>=0
    def project(key):
        x=data[key]
        if x.ndim==1:x=x[:,None]
        field=np.zeros((*use.shape,x.shape[1]),'f')
        field[use]=np.einsum('ijk,ij->ik',x[abc[t[use]]],b[use])
        return field
    a=project('R80 area')
    q=project('R80 form')
    regions=[]
    for x,y,w,h in [(889,368,23,27),(882,370,35,32),(894,404,9,10)]:
        roi=a[(y-300)*4:(y+h-300)*4,(x-850)*4:(x+w-850)*4]
        regions.append(dict(box=[x,y,w,h],mean=float(roi.mean()),half=float(np.mean(roi>.5))))
    images=[np.repeat(x,3,axis=2) if x.shape[2]==1 else x for x in [a,q*a,project('K40 digit')]]
    view=np.uint8(np.clip(np.hstack(images),0,1)*255)
    return view,regions

if __name__=='__main__':
    check()
    a,b='bone81map','bone84map'
    rows={k:json.loads((root/(k+'-report.json')).read_text())[1]for k in (a,b)}
    assert rows[a]['pose']==rows[b]['pose']==[-8,-7,-45,1,-12]
    left,old=examine(a)
    right,current=examine(b)
    assert old[0]['half']<.5 and current[0]['half']>.9
    assert all(not row['hits'] for row in rows.values())
    (root/'extent.json').write_text(json.dumps(dict(before=old,after=current,records=rows),ensure_ascii=False,indent=2)+'\n')
    cv2.imwrite(str(root/'coverage.png'),np.vstack((left,right)))
    print('指間の中央・領域のうち補正が半分以上の比率',old[0]['half'],current[0]['half'])
