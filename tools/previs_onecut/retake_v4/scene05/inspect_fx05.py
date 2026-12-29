"""水と噴流を取り付けた状態で支持点の実面、配管とノズルの開口を検査する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shoot05 import *
from equipment05 import apply,mesh,shoot as project
import spray,plume

def anchors(shot,folder):
    sc,c=shot.sc,shot.cape
    link.set_time(shot,47)
    for o,_,_,_,_,_ in shot.burn.cells.list:o.hide_viewport=False
    shot.dawn.update()
    dg=shot.dawn.depsgraph
    m=lambda o:np.asarray(o.evaluated_get(dg).matrix_world,dtype=float)
    hero=np.linalg.inv(m(c.hero))
    seat=sc.objects['Heat shield']
    plane=apply(hero@m(seat),mesh(seat,dg))
    z=plane[:,2].min();radius=np.linalg.norm(plane[:,:2],axis=-1).max()
    feet=[]
    for i in range(4):
        pad=sc.objects[f'Pad_Clamp_{i}1']
        o,=[o for o in pad.children if o.name.startswith('Manifold feeds')]
        local=mesh(o,dg)
        contact=local[local[:,2]>local[:,2].max()-.0001]
        feet.append((o,contact))
    rings=[]
    for o in c.ports:
        wall=next(v for v in o.children if v.name.startswith('Inconel wall'))
        rim=apply(np.linalg.inv(m(o))@m(wall),mesh(wall,dg))
        lip=rim[np.abs(rim[:,2])<.001]
        assert len(lip)>=168
        rings.append(lip)
    np.savez(folder/'actual_rim.npz',rings=rings,shoe=[part[1]for part in feet])
    print('STEP mount',[(o.name,len(points))for o,points in feet],flush=True)
    sc.frame_set(143)
    dg=shot.dawn.depsgraph
    view=m(shot.cam)
    regions=[]
    # 旧版で測った外板の近傍。静止した外板に当たった実座標を全時刻へ再投影する。
    for x in [683,709,730,750,775,805,836]:
        rays=[]
        for i in (-10,0,10):
            for j in (-10,0,10):
                ray=view[:3,:3]@np.array([(x+i-640)*36/(1280*shot.cam.data.lens),(150-j)*36/(1280*shot.cam.data.lens),-1])
                ok,pt,no,face,obj,matrix=sc.ray_cast(dg,Vector(view[:3,3]),Vector(ray),distance=40)
                if ok:rays.append(dict(x=x+i,y=210+j,name=obj.name,world=list(pt),normal=list(no),face=face))
        regions.append(dict(center=x,rays=rays))
    dump(folder/'witness.json',regions)
    print('VERIFIED panels',[(r['center'],sorted({k['name']for k in r['rays']}))for r in regions],flush=True)
    checks=[];aperture=[]
    streams=[o for o,*_,k in shot.burn.cells.list if k=='fuel']
    assert len(streams)==5
    depth=shot.burn.cells.shapes[4][2]
    for f in sorted({j/8 for j in range(142*8,255*8+1)}|{j/64 for j in range(149*64,153*64+1)}):
        sc.frame_set(int(f),subframe=f%1)
        dg=shot.dawn.depsgraph
        inv=np.linalg.inv(m(c.hero))
        floor=[]
        if f<=164:
            for o,points in feet:
                touch=apply(inv@m(o),points)
                r=np.linalg.norm(touch[:,:2],axis=1)-radius
                dz=z-touch[:,2]
                floor.append(dict(center=(np.linalg.norm(touch[:,:2].mean(axis=0))-radius)*1000,
                   inside=r.min()*1000,outside=r.max()*1000,gap=dz.min()*1000,contact=touch.tolist()))
        jets=[]
        for i,(bell,jet)in enumerate(zip(c.ports,streams)):
            M=np.linalg.inv(m(bell))@m(jet)
            jets.append(dict(offset_mm=float(np.linalg.norm(M[:2,3])*1000),z_m=M[2,3]+M[2,2]*depth*.5,
                direction=float(np.linalg.norm(M[2,:2])),world=m(jet).tolist(),port=m(bell).tolist()))
        checks.append(dict(f=f,jaws=floor,jets=jets))
        if f.is_integer() and 232<=f<=244:
            for i,(bell,rim)in enumerate(zip(c.ports,rings)):
                pixels=project(m(shot.cam),shot.cam.data.lens,apply(m(bell),rim))
                center=project(m(shot.cam),shot.cam.data.lens,m(bell)[:3,3])
                aperture.append(dict(f=int(f),n=int(f)+97,i=i,pixels=pixels.tolist(),center=center.tolist(),
                                  radii=np.linalg.norm(rim[:,:2],axis=1).tolist()))
    release=lambda k:[next((r['f']for r in checks if r['jaws'] and r['jaws'][i][k]>0),None) for i in range(4)]
    result=dict(plane=z,radius=radius,rows=checks,port=aperture,axis_release=release('center'),last_contact=release('inside'),
         closest=min(j['gap']for r in checks for j in r['jaws']),peak_mm=max(j['offset_mm']for r in checks for j in r['jets']),
         insertion=[min(j['z_m']for r in checks for j in r['jets']),max(j['z_m']for r in checks for j in r['jets'])])
    dump(folder/'fx_check.json',result)
    print('VERIFIED VFX',result['peak_mm'],result['last_contact'],result['closest'],result['insertion'],flush=True)
if __name__=='__main__':
    i=sys.argv.index('--')
    folder=Path(sys.argv[i+1])
    driver=rig(bpy.context.scene,folder,'launch')
    anchors(driver,folder)
    shoot(driver,folder,sys.argv[i+2])
