"""窓枠の旧雲の明線と棚先。撮影済みの原板で前回の処理を再現してから比較する。"""
from timeline import *
import numpy as np
import skyplate
import skylight
import importlib.util

def previous(root):
    spec=importlib.util.spec_from_file_location('earlier',root/'skylight.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.moon

def expose(op,raw,f):
    saved=skylight.moon
    try:
        skylight.moon=op
        image=skyplate.expose(raw,4,f,{})
    finally:skylight.moon=saved
    return image

def series(now,last):
    parent=OUT/'master_tests'
    dest=parent/now
    prev=parent/last
    assert sha(HERE/'skylight.py')==sha(dest/'skylight.py')
    earlier=previous(prev)
    readings=[]
    tiles=[]
    edges=[]
    for f in range(110,126):
        raw=get(old(4,f))
        before=expose(earlier,raw,f)
        after=expose(skylight.moon,raw,f)
        if f==120:
            for source,z in [(prev,before),(dest,after)]:assert np.array_equal(z,get(source/'04-0120-air.png'))
        imgs=[raw,before,after]
        patches=[pic[274:300,245:285] for pic in imgs]
        tiles.append(np.hstack(patches))
        edges.append(np.hstack([pic[140:180,345:389] for pic in imgs]))
        def luma(a):return np.rint(a[:,::-1]@[.2126,.7152,.0722]).astype(int)
        shelf=[int(max(luma(z[278:298,274]))) for z in imgs]
        post=[luma(z[159:163,369]).tolist()for z in imgs]
        delta=[int(abs(patches[k][:,:24].astype('f')-patches[0][:,:24]).max())for k in [1,2]]
        readings.append(dict(f=f,source=sha(old(4,f)),shelf=shelf,post=post,face_max_delta=delta))
        if f in (114,115,116,120):print(f,shelf,post,delta,flush=True)
    for data,label in ((tiles,'shelf'),(edges,'pillar')):
        for i in (0,8):
            section=cv2.resize(np.vstack(data[i:i+8]),None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST)
            assert cv2.imwrite(str(dest/f'{label}{110+i}.png'),section)
    dump(dest/'inserts.json',dict(previous=sha(prev/'skylight.py'),current=sha(dest/'skylight.py'),
       order=['v5',last,now],series=readings))

if __name__=='__main__':series(*sys.argv[1:])
