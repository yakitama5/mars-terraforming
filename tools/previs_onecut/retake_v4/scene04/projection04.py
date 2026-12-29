"""実カメラからの見通しを測定。見つけやすさの参考値は支給モデルの実投影から求める。"""
from cover04 import *
from gallery04 import plot
def rot():
    c,s=np.cos(np.deg2rad(63)),np.sin(np.deg2rad(63))
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def project(r,x):
    m=np.array(r['camera_world'])
    d=(np.asarray(x)-np.asarray(r['room_m']))@rot().T@m[:3,:3]
    return np.array([640,360])+np.array([-1,1])*d[...,:2]*r['lens_mm']*1280/36/d[...,2,None]
def bbox(x):return [*x.min(axis=0).tolist(),*x.max(axis=0).tolist()]if len(x)else None
def clear(body,cam,pts):
    return body.occlusion(cam,pts)<1.e-5
def report(path):
    poses={r['frame']:r for r in read(CACHE/'survey01/trace.json')['rows']}
    labels=np.load(path/'topology.npz')['labels']
    tri=np.load(path/'mesh/0000000.npz')['tri']
    body=Mesh(len(tri))
    data=[]
    groups=['L_Thumb3','L_Index3','L_Mid3','R_Hand','R_Index3','R_Pinky3','R_Mid3','R_Thumb3']
    masks={k:labels==k for k in groups}
    for s in 'LR':
        masks[s+'_grasp']=np.logical_or.reduce([np.char.startswith(labels,s+'_'+d)for d in ('Index','Mid','Thumb','Pinky','Ring','Hand')])
    union=np.logical_or.reduce(list(masks.values()))
    for file in sorted((path/'mesh').glob('*.npz')):
        f=int(file.stem)/32
        if f<34:continue
        r=poses[f]
        camera=np.asarray(r['room_m'])
        z=np.load(file)
        xyz=np.ascontiguousarray(z['xyz'],'d')
        body.refresh(xyz,z['tri'])
        pixel=project(r,xyz)
        visible=np.zeros(len(labels),bool)
        visible[union]=clear(body,camera,xyz[union])
        row=dict(f=f)
        for k,mask in masks.items():
            v=mask&visible
            row[k]=dict(total=int(mask.sum()),visible=int(v.sum()),bounds=bbox(pixel[mask]),near=bbox(pixel[v]),
                        center=pixel[mask].mean(axis=0).tolist())
        a,b=[pixel[masks[k]]for k in ('L_Index3','L_Thumb3')]
        row['terminal_gap_px']=float(np.sqrt(np.min(np.sum((a[:,None]-b)**2,axis=2))))
        row['terminal_center_px']=float(np.linalg.norm(a.mean(axis=0)-b.mean(axis=0)))
        pen=z['pen'];pp=project(r,pen);zvis=clear(body,camera,pen)
        row['pen']=dict(bounds=bbox(pp),near=bbox(pp[zvis]),total=len(pp),visible=int(zvis.sum()))
        data.append(row)
    dump(path/'projected.json',data)
    return {r['f']:r for r in data}
def both():
    two=report(HAND)
    if not (CACHE/'hand01/mesh/0000000.npz').exists():
        print('原初の診断姿勢がないため採用姿勢のみ測定')
        return
    one=report(CACHE/'hand01')
    keys=sorted(set(k for k in two if 87<=k<=166))
    def s(d,k):
        return np.array([d[i][k]['visible']for i in keys])
    def a(d,k):return np.array([d[i][k]for i in keys])
    plot(HAND/'visibility.png','休止姿勢を調整する前後　前腕や顔に遮られない右手掌の実頂点・左母指と示指の投影',keys,[
           ('vertices',dict(before=s(one,'R_Hand'),after=s(two,'R_Hand'))),
           ('px',dict(before=a(one,'terminal_center_px'),after=a(two,'terminal_center_px'))),
           ('px',dict(before=a(one,'terminal_gap_px'),after=a(two,'terminal_gap_px'))),
           ('vertices',dict(pencil_before=s(one,'pen'),pencil_after=s(two,'pen')))],
           [87,115,130,137,145,157])
    print([(k,one[k]['R_Hand']['visible'],two[k]['R_Hand']['visible'],round(two[k]['terminal_gap_px'],3))for k in keys if k<=130])
if __name__=='__main__':both()
