"""接写で見える袖口の境界を深度比較。"""
from seam09 import *
from shellcheck import raster,Image,ImageDraw
from fitting import Patches,lib
labels=np.load(OLD/'topology.npz')['labels']
metrics={}
def run(name,f):
 m,pix,p,n=mapping(name,f)
 q=m['xyz'];t=m['tri'];b=m['band'];bt=m['band_tri']
 skin,cloth=regions(labels,t)
 use=(cloth|skin)[t[:,0]]&(np.linalg.norm(q[t[:,0]]-b.mean(0),axis=1)<.164)
 pts=pix(np.vstack([q,b]))
 img=raster(pts,np.vstack([t[use],bt+len(q)]),np.r_[np.where(skin[t[use,0]],0,3),np.ones(len(bt),int)])
 a=Patches(bt,np.arange(len(bt)));a.update(b.astype(float))
 c=Patches(t,cloth[t[:,0]]);c.update(q.astype(float))
 d=np.zeros(15)
 total=lib.pair_distance(a.buf,c.buf,0,.04,d.ctypes.data)
 zone=np.array(img)[:,:,1]==163
 area=zone[460:486,545:570]
 extent=zone[447:501,516:620].argmax(axis=1)+516
 row=metrics.setdefault(name,{})[f]=dict(shirt_surface_pairs=total,old_point_pixels=int(area.sum()),region=[545,460,570,486],
             leftmost_at_F325=int(extent.min()) if f==325 else None,
             projected_edge_px=extent.tolist() if f==325 else None)
 print(name,f,total,row['old_point_pixels'],row['leftmost_at_F325'])
 return img.crop((380,365,750,690))
if __name__=='__main__':
 name=sys.argv[1]
 assert name.startswith(('motion09','try09'))
 board=Image.new('RGB',(740,975))
 for i,v in enumerate(['motion08',name]):
    for j,f in enumerate((307,325,290)):board.paste(run(v,f),(i*370,j*325))
 board.save(ROOT/name/'fold.png')
 (ROOT/name/'fold.json').write_text(json.dumps(metrics,indent=2))
