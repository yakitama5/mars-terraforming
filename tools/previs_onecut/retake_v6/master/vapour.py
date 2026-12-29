"""CPUで読み出す月前の三次元雲。既存素材の原点、セル、散乱係数を保存。"""
from pathlib import Path
import hashlib
import json
import numpy as np
import openvdb

root=Path(__file__).resolve().parents[2]
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
origin=root/'assets/v4_retake_assets/scene03/clouds'/digest(root/'retake_v4/scene03/clouds03.py')[:16]
folder=root/'assets/v6_retake_assets/atmosphere'
folder.mkdir(exist_ok=True)
info={}
for name in ('anvil','horsetail','swell'):
    p=origin/(name+'.vdb')
    meta=json.loads(p.with_suffix('.json').read_text())
    assert digest(p)==meta['sha256']
    items=[]
    for channel in ('density','silver'):
        layer=openvdb.read(str(p),channel)
        field=np.zeros(meta['shape'],'f')
        layer.copyToArray(field,ijk=(-512,-38,-48))
        assert np.isfinite(field).all()and field.max()>0
        items.append(field.transpose(2,0,1))
    out=folder/(name+'.npy')
    np.save(out,np.stack(items,axis=-1).copy(order='C'))
    info[name]=dict(grid=meta['sha256'],volume=digest(out),shape=[96,1024,76,2])
    print('VERIFIED',name,info[name]['volume'],flush=True)
(folder/'layers.json').write_text(json.dumps(info,indent=2)+'\n')
