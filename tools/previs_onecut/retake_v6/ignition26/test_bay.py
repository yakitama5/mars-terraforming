"""ローカル形状・反射ノードとカメラ方位の試験。レンダーは呼ばない。"""
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np, bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parents[1]/'v3')]
from ignition26 import service
sc=bpy.context.scene
root=bpy.data.objects.new('Local platform',None)
sc.collection.objects.link(root)
args=SimpleNamespace(sc=sc,dawn=bpy.context.view_layer,cape=SimpleNamespace(root=root))
out=service.asset.OUT
meta=service.mount(args,out)
print('VERIFIED',meta,flush=True)
assert meta['embedded']==[8192,8192]
assert len(meta['brackets'])==4
plates=np.load(out/'manifolds.npy')
assert np.isfinite(plates).all()
print('RADIAL',np.linalg.norm(plates[:,:,:2],axis=2).min(),np.linalg.norm(plates[:,:,:2],axis=2).max())
import json
meta.update(triangles=len(plates),extent=[fn(plates,axis=(0,1)).tolist() for fn in (np.min,np.max)])
(out/'mounted.json').write_text(json.dumps(meta,indent=2)+'\n')
