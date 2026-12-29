"""散水の三系統を台の座標で再計算し、実カメラの露光範囲への寄与を測る。レンダーなし。"""
import sys,bpy,json
from pathlib import Path
from types import SimpleNamespace as Box
import numpy as np
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
ROOT=BASE/'assets/v6_retake_assets/scene05'
sys.path[:0]=[str(HERE),str(BASE/'retake_v4/scene05'),str(BASE/'v3'),str(ROOT.parent/'reference/kit')]
import wake,spray,skirts
from ascent import smooth
read=lambda p:json.loads(p.read_text())

def test(source,target):
    prior=ROOT/source
    dest=ROOT/target
    dest.mkdir(exist_ok=True)
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    origin=read(prior/'qa/rail.json')['pad_origin']
    theta=np.deg2rad(153.)
    a,b=np.cos(theta),np.sin(theta)
    rot=np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])
    pad=bpy.data.objects.new('Anchor',None)
    sc.collection.objects.link(pad)
    main=spray.Firemain(sc,pad)
    rebound=skirts.Rebound(Box(sc=sc,cape=Box(root=pad),deluge=main))
    def pressure(n):
        return (1.-.299*smooth(n,254,318))*(1.-smooth(n,458,558))
    spray.wet=pressure
    layer=Box(water=main,pressure=pressure)
    records={}
    for f in [345,355,405,478]:
        record=read(prior/f'frames/{f:04}.json')
        cam=record['camera']
        M=np.array(cam['camera_world'])
        lens=854.*cam['lens_mm']/cam['sensor_mm']
        captured={}
        def intercept(self,n,p=None,v=None,width=None,ratio=1.):
            if p is None:return 0
            captured[self.name]=(p,v,width,np.broadcast_to(ratio,len(p)))
            return int((width>0.).sum())
        spray.Flecks.show=intercept
        p=wake.Wake.steam(layer,f)
        b=rebound.update(f)
        sample=records[str(f)]={}
        print('DROPS',f,p,b,record['vfx']['particles'],record['vfx']['deck'])
        for k,(p,v,r,ratio) in captured.items():
            local=(p@rot+origin-M[:3,3])@M[:3,:3]
            xy=[427.,240.]+local[:,:2]*[-lens,lens]/local[:,2:3]
            projected=-lens*r/local[:,2]
            area=np.pi*ratio*projected**2
            def count(x,y,u,w):
                mask=(projected>.001)&(xy[:,0]>=x)&(xy[:,0]<u)&(xy[:,1]>=y)&(xy[:,1]<w)
                return dict(n=int(mask.sum()),overlap=float(area[mask].sum()/((u-x)*(w-y))),
                   center=np.average(p[mask],axis=0,weights=area[mask]).tolist()if np.any(mask)else None)
            sample[k]=dict(left=count(66,331,193,359),ring=count(266,330,490,375),center=count(134,275,264,335))
            print('FX',f,k,*[round(d['overlap'],2)for d in sample[k].values()],flush=True)
            np.savez_compressed(dest/f'{f}-{k}.npz',xy=xy,xyz=p,v=v,r=r,rpx=projected,area=area)
    (dest/'projection.json').write_text(json.dumps(records,indent=2)+'\n')

if __name__=='__main__':test(*sys.argv[sys.argv.index('--')+1:])
