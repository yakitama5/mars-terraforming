"""I01l 実メッシュの稈、籾、地面、厚みと光沢のパラメータを測る。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from blade_scan import *
from mathutils.bvhtree import BVHTree
from grip import faces
import blade,hashlib

def bounds(v):return np.percentile(v,[0,10,50,90,100]).tolist()
def vec(v):return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def xywidth(left,right):
    center=(left+right)*.5
    axis=vec(np.gradient(center,axis=0))
    perp=np.stack([-axis[:,1],axis[:,0]],1)
    return np.abs(((right-left)*perp).sum(1))

def closest(points,faces):
    # 細長い三角形では単精度BVHの最近点がずれる。投影と辺への距離を倍精度で全比較。
    a,b,c=faces.transpose(1,0,2)
    n=vec(np.cross(b-a,c-a))
    q=points[:,None]
    plane=q-((q-a)*n).sum(2,keepdims=True)*n
    valid=np.ones(plane.shape[:2],bool)
    candidates=[]
    for x,y in [(a,b),(b,c),(c,a)]:
        v=y-x
        valid&=(np.cross(v,plane-x)*n).sum(2)>=0.
        frac=((q-x)*v).sum(2)/np.square(v).sum(1)
        candidates.append(x+v*np.clip(frac,0,1)[...,None])
    candidates.append(np.where(valid[...,None],plane,np.inf))
    allp=np.concatenate(candidates,axis=1)
    best=np.square(allp-q).sum(2).argmin(1)
    return allp[np.arange(len(points)),best]

def measure(sc):
    sc.frame_set(536)
    graph=bpy.context.evaluated_depsgraph_get()
    ground=sc.objects['Serengeti basin • continuous eroded floor'].evaluated_get(graph)
    floor=BVHTree.FromPolygons(world(get_xyz(ground.data.vertices),ground).tolist(),faces(ground).tolist(),all_triangles=True)
    log=[]
    for ob in sc.objects:
        if not ob.name.startswith(blade.BANK):continue
        model=ob.evaluated_get(graph)
        v=world(get_xyz(model.data.vertices),model).astype('d')
        projected=project(v)
        f=faces(model)
        for k in blade.START:
            ids=f[(f.min(1)>=k)&(f.max(1)<k+10)]
            assert len(ids)==8
            nearest=closest(v[k+10:k+244:9],v[ids])
            ends=v[k:k+10]
            core=ends.reshape(-1,2,3).mean(1)
            root=core[0]
            pt,_,_,d=floor.ray_cast((root+[0,0,.6]).tolist(),[0,0,-1],1.2)
            gap=float(root[2]-pt[2])*1000
            xy=projected[k:k+10]
            tw=xywidth(xy[::2],xy[1::2])
            branches=[]
            for idx in range(k+10,k+244,9):
                origin=v[idx]
                hit=nearest[(idx-k-10)//9]
                d=np.linalg.norm(origin-hit)
                # 冠毛は籾先へ差し込む。2枚の面が重なる区間で幅を確認。
                base=projected[idx:idx+9]
                hull=f[(f.min(1)>=idx)&(f.max(1)<idx+4)]
                target=BVHTree.FromPolygons(v.tolist(),hull.tolist(),all_triangles=True)
                foot=v[idx+4:idx+6].mean(0)
                d2=target.find_nearest(foot)[3]
                branches.append(dict(attach_mm=1000*d,attach_px=float(np.linalg.norm(project(np.array([hit]))[0]-base[0])),
                    bristle_mm=1000*d2,xy=base[0].tolist(),husk_px=float(np.linalg.norm(base[2]-base[1]))))
            log.append(dict(name=ob.name,core=int(k),root_mm=gap,stem_px=tw.tolist(),branches=branches))
    allbranches=[r for obj in log for r in obj['branches']]
    patch=[r for r in allbranches if 540<=r['xy'][0]<=735 and 90<=r['xy'][1]<=150]
    line=[r for obj in log if obj['name'].endswith('05')for r in obj['branches']if 543<=r['xy'][0]<=558]
    def summarize(rows):
        return dict(n=len(rows),separate=sum(r['attach_mm']>.01 for r in rows),
            **{k:bounds([r[k] for r in rows])for k in ['attach_mm','attach_px','husk_px','bristle_mm']})
    info=dict(gaps=bounds([o['root_mm']for o in log]),stem_px=bounds([d for o in log for d in o['stem_px'][2:]]),
              all=summarize(allbranches),hill=summarize(patch),near550=summarize(line))
    print('BANK',info,flush=True)
    return dict(summary=info,detail=log)

def signature():
    h=hashlib.sha256()
    for o in sc.objects:
        if o.name.startswith(blade.BANK):continue
        if o.name.startswith('Steppe '):
            h.update(get_xyz(o.data.vertices).tobytes())
            for key in o.data.shape_keys.key_blocks:
                h.update(get_xyz(key.data).tobytes())
        elif o.type in ('LIGHT','CAMERA'):
            h.update(str([o.name,list(o.location),getattr(o.data,'energy',None)]).encode())
    return h.hexdigest()

def test():
    before=measure(sc)
    hash0=signature()
    record=blade.apply(sc)
    after=measure(sc)
    hash1=signature()
    assert hash0==hash1
    ids=json.loads((out/'clumps.json').read_text())
    stats={}
    for i,n,leaves in [(0,14,12),(1,12,10)]:
        label=f'Steppe {i}'
        ob=sc.objects[label]
        f=faces(ob)
        assert (f[:,0]//n==np.arange(len(f))//(n-2)).all()
        sel=np.isin(np.arange(len(ob.data.vertices))//(n*leaves),ids[label])
        color,param=[get_xyz_attr(ob,k)[sel]for k in blade.SLOTS]
        thick=param[:,1]
        dry=param[:,2]
        rough=.55+.27*dry
        rgb=color.T
        hue=np.degrees(np.arctan2(1.73205*(rgb[1]-rgb[2]),2*rgb[0]-rgb[1]-rgb[2]))
        # 等方GGX 正面ピーク。入射光、実写の露光値、色変換は含めない。
        peak=(.08*.19)/(4*np.pi*rough**4)
        stats[label]=dict(pigment_deg=bounds(hue),roughness=bounds(rough),ggx_normal=bounds(peak),
            transmission_center=bounds(.67-.43*thick),source_ggx_normal=.08*.56/(4*np.pi*.43**4))
    c.write(out/'audit.json',dict(before=before,after=after,report=record,materials=stats,signature=hash1))

def get_xyz_attr(ob,key):
    data=ob.data.attributes[key].data
    val=np.empty((len(data),3),'f')
    data.foreach_get('vector',val.ravel())
    return val
if __name__=='__main__':test()
