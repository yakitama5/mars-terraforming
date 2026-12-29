"""取得したGLBのデータだけを展開。03_Runの全関節と足裏位置を実測。"""
import numpy as np
import json,struct,hashlib
from pathlib import Path
path=next(Path('.').glob('*.glb'))
source=path.read_bytes()
assert 'sha256:'+hashlib.sha256(source).hexdigest()==next(a['digest'] for a in json.load(open('release.json'))['assets'] if a['name']==path.name)
tag,version,length,n,label=struct.unpack_from('<4sIII4s',source)
assert tag==b'glTF' and version==2 and length==len(source) and label==b'JSON'
j=json.loads(source[20:20+n])
base=28+n
assert source[24+n:28+n]==b'BIN\0'
def read(k):
 a=j['accessors'][k]
 b=j['bufferViews'][a['bufferView']]
 assert 'byteStride' not in b and not a.get('normalized')
 return np.frombuffer(source,{5126:'<f4',5121:'u1',5123:'<u2'}[a['componentType']],count=a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']],offset=base+b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1).copy()
a=next(a for a in j['animations'] if a['name']=='03_Run')
skin=j['skins'][0]
T=np.arange(53)/30
channels={}
for c in a['channels']:
 s=a['samplers'][c['sampler']]
 t=read(s['input']).ravel()
 v=read(s['output']).astype(float)
 if s.get('interpolation')=='STEP':
  assert len(v)==2 and np.allclose(v[0],v[-1],atol=1e-5)
  v=v[np.searchsorted(t,T,side='right').clip(1,len(t))-1]
 else:
  assert len(t)==len(T) and np.allclose(t,T)
 channels[c['target']['node'],c['target']['path']]=v
nodes=j['nodes']
world=np.zeros((53,len(nodes),4,4))
def eval_node(i,parent):
 m=nodes[i]
 def get(key,default):
  return channels.get((i,key),np.tile(m.get(key,default),(53,1)))
 p=get('translation',[0,0,0])
 q=get('rotation',[0,0,0,1])
 scale=get('scale',[1,1,1])
 x,y,z,w=(q/np.linalg.norm(q,axis=1)[:,None]).T
 rot=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
               [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
               [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]).transpose(2,0,1)
 mat=np.tile(np.eye(4),(53,1,1))
 mat[:,:3,:3]=rot*scale[:,None,:]
 mat[:,:3,3]=p
 world[:,i]=parent@mat
 for child in m.get('children',[]): eval_node(child,world[:,i])
for k in j['scenes'][0]['nodes']:eval_node(k,np.eye(4))
joints=skin['joints']
names=[nodes[i]['name'] for i in joints]
bind=read(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
palette=world[:,joints]@bind
np.savez_compressed('run.npz',time=T,names=names,world=world[:,joints],inverse_bind=bind)
attrs=j['meshes'][0]['primitives'][0]['attributes']
indices=read(attrs['JOINTS_0'])
weights=read(attrs['WEIGHTS_0'])
verts=read(attrs['POSITION'])
assert np.max(abs(weights.sum(axis=1)-1))<1e-5
feet={}
for leg in ['fore','hind']:
 for side in ['L','R']:
  main='manus' if leg=='fore' else 'pes'
  key=leg+'.'+side
  ids=[names.index('DEF-'+name+'.'+side) for name in (main,'pad_'+leg)]
  group=(weights*np.isin(indices,ids)).sum(axis=1)>.5
  group &= verts[:,1]<.22
  I=indices[group]
  W=weights[group]
  V=verts[group]
  X=np.c_[V,np.ones(len(V))]
  Y=np.array([np.einsum('vi,vijk,vk->vj',W,M[I,:3],X) for M in palette])
  low=Y[:,:,1].min(axis=1)
  sole=Y[:,V[:,1]<.04].mean(axis=1)
  print(key,len(V),V.min(axis=0),V.max(axis=0))
  print('mm',np.round(low*1000).astype(int).tolist())
  print('z',np.round(sole[:,2]*100).astype(int).tolist())
  feet[key]=dict(samples=len(V),joints=[names[i] for i in ids],min_y_m=low.tolist(),sole_center_m=sole.tolist())
summary=dict(joints=len(joints),nodes=names,clips=[clip['name'] for clip in j['animations']],
             fps=30,duration_s=T[-1],times=T.tolist(),channels=len(channels),vertices=len(verts),
             axis='Y up, +Z forward, m',feet=feet,
             loop_max_translation_m=np.linalg.norm(world[0,joints,:3,3]-world[-1,joints,:3,3],axis=1).max())
Path('run.json').write_text(json.dumps(summary,indent=2))
