"""爪の面積・検査角での見え方、末節同士の間隔。マイナスは交差対数。"""
from fitting import ROOT,np,OLD,json,Patches
from PIL import Image,ImageDraw
from shellcheck import raster
import sys

def measure(take,fit):
    destination=ROOT/take
    source=ROOT/fit
    topology=np.load(OLD/'topology.npz')
    labels=topology['labels']
    key='R_Index3'
    digit=labels==key
    info=np.load(source/'325.npz')
    x,y,z=info['nails'].T
    painted=x*x*(.71+.29*x*x)+y*y*(.64+.36*y*y)
    if take in ('motion06','motion07','motion08'):
        u=np.clip((-.22-y)/.63,0.,1.)
        painted+=.195*x*x*u*u*u*(10.+u*(-15.+6.*u))
        nail=(painted<.935)&(z>.23)
    else:nail=(painted<.96)&(z>.23)
    meta=json.loads((ROOT/'gesture02/side/0325.json').read_text())['macro']
    o=np.array(meta['local'])
    b=np.array(meta['target'])-o
    b/=np.linalg.norm(b)
    u=np.cross(b,[0.,0.,1.]);u/=np.linalg.norm(u)
    w=np.cross(b,u)
    n=np.stack([u,w,b],axis=1)
    data={}
    pic=Image.new('RGB',(1380,910),'#0f1623')
    for file in sorted(destination.glob('0*.npz')):
        f=int(file.stem)/32.
        m=np.load(file)
        p=m['xyz'].astype(float)
        t=m['tri']
        row=data[f]={}
        if f in [230,270,290,307,325,350]:
            tri=t[digit[t].any(1)]
            pts=p[tri]*1000
            area=.5*np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)
            row['nail_area_mm2']=float(np.dot(area,nail[tri].mean(1)))
            old=np.load(ROOT/'motion03'/file.name)['xyz'].astype(float)
            row['contour_p95_mm']=float(np.percentile(np.linalg.norm(p[digit]-old[digit],axis=1)*1000.,95))
        for side in ('L','R'):
            surfaces=[]
            for tag in ('Mid','Ring','Pinky'):
                distal=np.isin(labels,[side+'_'+tag+suffix for suffix in ('2','3')])
                face=Patches(t,distal[t].all(1))
                face.update(p)
                surfaces.append(face)
                if tag!='Mid':row[side+'_'+tag+'_height_mm']=float((p[distal,2].min()-.7826)*1000.)
            row[side+'_Mid/Ring']=surfaces[0].gap(surfaces[1])
            row[side+'_Ring/Pinky']=surfaces[1].gap(surfaces[2])
        band=m['band'].astype(float)
        bt=m['band_tri']
        surface=Patches(bt,np.arange(len(bt)))
        surface.update(band)
        row['cuff_self']=surface.gap(surface,True)
        if f==325:
            mask=np.linalg.norm(p[t[:,0]]-np.array(meta['target']),axis=1)<.155
            q=np.vstack([p,m['pen']])
            faces=np.vstack([t[mask],topology['pencil']+len(p)])
            code=np.r_[np.where(nail[t[mask]].sum(1)>=2,1,np.where(digit[t[mask]].any(1),2,0)),np.full(len(topology['pencil']),3)]
            xyz=(q-o)@n
            xy=xyz[:,:2]/xyz[:,2,None]*meta['lens']*1280./36.+[690.,455.]
            pic=raster(np.c_[xy,-xyz[:,2]],faces,code)
            pic.save(destination/'digits.png')
            pic.resize((690,455)).save(destination/'digits-small.png')
        print(f,{k:round(v,3)for k,v in row.items()if v<0 or k.startswith('nail')})
    (destination/'digits.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':measure(*sys.argv[1:])
