"""実写対照用の側面測定。元の走行クリップの接地に合わせた変形後頂点を記録。"""
from donor import *
import os
os.chdir(REF)
# GLBの埋め込みコードは読み込まない。関節と逆バインド行列は原典照合済みのNPZを使用。
data=np.load(REF/'run.npz')
palette=data['world']@data['inverse_bind']
raw=next(REF.glob('*.glb')).read_bytes()
length=struct.unpack_from('<I',raw,12)[0]
j=json.loads(raw[20:20+length])
primitive=j['meshes'][0]['primitives'][0]
def read(key):
    a=j['accessors'][key]
    b=j['bufferViews'][a['bufferView']]
    components={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
    return np.frombuffer(raw,{5126:'<f4',5121:'u1',5123:'<u2'}[a['componentType']],a['count']*components,
                         28+length+b.get('byteOffset',0)+a.get('byteOffset',0)).reshape((-1,components))
I,W,V=[read(primitive['attributes'][s])for s in ('JOINTS_0','WEIGHTS_0','POSITION')]
vertices=np.c_[V,np.ones(len(V))]
projections=[]
for k in range(21):
    M=sample(palette,(7+k*1.3)%26)
    q=np.einsum('vi,vijk,vk->vj',W,M[I,:3],vertices)
    projections.append(q[:,[2,1]].astype('f'))
np.savez_compressed(REF/'study_only/profile_donor.npz',points=projections,tri=read(primitive['indices']).reshape(-1,3))
