"""同じ三角形を接平面へ落として各座金の内外へ素地が突き抜けないか調べる。"""
from timeline import *
import numpy as np
import ast
sys.path.insert(0,str(SRC/'scene07'))
import fasteners
from washers import basis
src=SRC/'scene07/laminate07.py'
marks=np.array(ast.literal_eval(next(a.value.args[0]for a in ast.parse(src.read_text()).body if isinstance(a,ast.Assign)and a.targets[0].id=='STUDS')))
d=OUT/'scene07'/sys.argv[1]
report={}
with np.load(d/'tripo_node_01a28cea.npz')as z:
 p,weights,heads,parts=fasteners.machinist(z['xyz'],marks)
 tri=z['tri']
m={a['i']:a for a in parts}
for i,part in m.items():
 c,u,v,n=basis(m,i)
 r=part['r']
 pp=((p-c)@np.array([u,v,n]).T)/r
 g=pp[tri]
 g=g[(g[:,:,:2].min(1)<1.8).all(1)&(g[:,:,:2].max(1)>-1.8).all(1)&(g[:,:,2].max(1)>-.5)&(g[:,:,2].min(1)<.5)]
 t=np.arange(360)*np.pi/180
 z=np.linspace(.75,1.4,66)
 x=z[:,None]*np.cos(t);y=z[:,None]*np.sin(t)
 hi=np.full_like(x,-2.)
 for a,b,c in g:
  n2=np.cross(b-a,c-a)
  if n2[2]<=1e-10:continue
  x1,y1=x-a[0],y-a[1]
  r1,r2=b-a,c-a
  aa=(x1*r2[1]-y1*r2[0])/n2[2]
  bb=(r1[0]*y1-r1[1]*x1)/n2[2]
  k=(aa>=0)&(bb>=0)&(aa+bb<=1)
  hi[k]=np.maximum(hi[k],(a[2]+aa*r1[2]+bb*r2[2])[k])
 # 頭の外と座金の平坦部。最も深い溝の底は半径の0.08倍。
 zone=hi[z<=.97]
 assert np.all((-.07<zone)&(zone<.08))
 report[i]=dict(samples=int(zone.size),height_over_radius=np.percentile(zone,[0,10,50,90,100]).tolist())
 print('VERIFIED seat',i,report[i]['samples'],float(zone.min()),float(zone.max()))
dump(OUT/'master_tests/washer'/(d.name+'-seat.json'),report)
