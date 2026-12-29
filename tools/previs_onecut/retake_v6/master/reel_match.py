"""試写で採用したカメラと本番露光を全コマ照合する。画角は投影後の四隅でも比較。"""
from timeline import *
from continuity import FIELDS
from changed_leaves import changed_leaves
from gates import book,history
from roll import select
import numpy as np


def pair(a,b):
    sizes=[(854,480),(1280,720)]
    for (w,h),cam in zip(sizes,[a,b]):
        sx,sy=cam['pixel_aspect']
        assert abs((w*sx)/(h*sy)-16/9)<1.e-6 and cam['fps']==FPS
        assert cam['shutter_frames']==.5 and cam['sensor_fit']=='HORIZONTAL'
        assert abs(cam['sensor_height_mm']-cam['sensor_mm']*9/16)<2.e-6
    changed=list(changed_leaves(a,b))
    # 854×480の非正方画素と本番の正方画素による投影の丸めを別に測る。
    allowed={'projection','pixel_aspect','sensor_height_mm','fov_y_rad','projection_error_rad'}
    assert all(k in a and a[k]==b[k] for k in FIELDS)
    for path,x,y,d in changed:
        k=path[0]
        assert k in allowed and d is not None,(path,x,y)
        if k not in ('projection','pixel_aspect'):assert d<2.e-6,(path,x,y)
    # クリップ空間の四隅への視線を、試写から本番へ投影し直す。
    corners=np.array([[x,y,0.,1.]for x in (-1.,1.)for y in (-1.,1.)]).T
    remap=b['projection']@np.linalg.solve(a['projection'],corners)
    delta=(remap[:2]/remap[3:]-corners[:2]).T*[640.,360.]
    discrepancy=float(np.linalg.norm(delta,axis=1).max())
    assert discrepancy<.001,discrepancy
    return dict(corner_px=discrepancy,vertical_rad=abs(a['fov_y_rad']-b['fov_y_rad']))


def check(stage,index,s):
    assert stage=='C'
    root=book('C',index)
    ref=book('B',len(history('B')))
    evidence=read(ref/'order.json')
    assert read(ref/'print.json')['order']==sha(ref/'order.json')
    first,last=next((a,b)for i,_,a,b in select(stage,index)if i==s)
    rows=[]
    for f in range(first,last+1):
        g=number(s,f)
        cams=[]
        signatures=[]
        for t in (evidence[g-1],read(root/f'log/{g:04}.json')):
            assert t['G']==g and t['frame']==f and t['scene']==s and t['rendered']
            path=(BASE/t['input']).with_suffix('.json')
            assert sha(path)==t['receipt']
            info=read(path)
            assert info['sha256']==t['input_hash']
            cams.append(info['state']['view']['camera'] if s==7 else info['camera'])
            signatures.append(t['receipt'])
        rows.append(dict(frame=f,G=g,exposures=signatures,**pair(*cams)))
    record=dict(scene=s,frames=len(rows),fields=list(FIELDS),program=sha(Path(__file__)),
        comparison=sha(HERE/'changed_leaves.py'),before=sha(ref/'order.json'),rows=rows,
        peak_px=max(r['corner_px']for r in rows),peak_rad=max(r['vertical_rad']for r in rows))
    if s==2:
        files=[OUT/'scene02'/t/'trajectory.json'for t in ('previewV6_01','masterV6_01')]
        x,y=map(read,files)
        assert x['rows']==y['rows']and len(x['rows'])==2841
        actual=list(changed_leaves(x['terminal'],y['terminal']))
        for path,a,b,d in actual:
            assert path[-1]=='fov_y_rad_s' and d<1.e-7 and path[1] in ('left','right')
        for r in (x,y):
            assert r['terminal']['rates']['left']==r['terminal']['rates']['right']
        record.update(trajectory=[sha(f) for f in files],count=len(x['rows']),delta=actual)
    dump(root/f'camera/s{s}.json',record)
    print('CAMERA',s,len(rows),record['peak_px'],record['peak_rad'],flush=True)


if __name__=='__main__':
    for s in list(map(int,sys.argv[3:]))or [2,4,5,6,7]:check(sys.argv[1],sys.argv[2],s)
