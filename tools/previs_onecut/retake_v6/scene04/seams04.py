"""面対の最近点と連結成分グラフ。等密度重心の支持判定はseattools04.pyを使用。"""
from fitting import ROOT,OLD,Patches,np,json,ct,lib
from islands04 import components
from seattools04 import review
import sys
from itertools import combinations

def survey(name):
    folder=ROOT/name
    a=np.load(folder/'layout.npz')
    result={}
    for key in a.files:
        if key.endswith('_tri'):continue
        p,t=a[key].astype(float),a[key+'_tri']
        parts=components(p,t)
        boxes=[]
        surfaces=[]
        for v,f in parts:
            low,high=((p[v]-[0.,0.,.78])*1000).min(0),((p[v]-[0.,0.,.78])*1000).max(0)
            meshes=Patches(t,f)
            meshes.update(p)
            surfaces.append(meshes)
            boxes.append(dict(low=low.tolist(),high=high.tolist(),triangles=int(f.sum())))
        edges=[]
        for i,j in combinations(range(len(parts)),2):
            d=np.zeros(15)
            hits=lib.pair_distance(surfaces[i].buf,surfaces[j].buf,0,1.5,d.ctypes.data)
            edges.append(dict(pair=[i,j],mm=float(d[0]*1000),hits=int(hits),a=(1000*d[3:6]).tolist(),b=(1000*d[6:9]).tolist()))
        for i,box in enumerate(boxes):
            if not edges:continue
            e=min((e for e in edges if i in e['pair']),key=lambda e:e['mm'])
            print(key,i,'min',e['pair'],np.round(e['mm'],4),'hits',e['hits'],np.round(e['a'],2),np.round(e['b'],2))
        result[key]=dict(parts=boxes,pairs=edges)
    (folder/'seams.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':survey(sys.argv[1])
