"""黒白差と独立に、1本のカメラレイが受けた背景と散乱光を別の光群として記録。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base05 import *
import layer05,plate05,bpy,numpy as np
sys.path.insert(0,str(SRC.parent/'scene02'))
import linear
def extract(sc,path):
    # 色変換、粒子、デノイズ、Glareより前の面を一つのEXRから切り分ける。
    ims=sc.render.image_settings
    ims.media_type='MULTI_LAYER_IMAGE'
    ims.file_format='OPEN_EXR_MULTILAYER'
    ims.color_depth='32'
    ims.exr_codec='NONE'
    exr=path.with_suffix('.exr')
    bpy.data.images['Render Result'].save_render(str(exr),scene=sc)
    ims.media_type='IMAGE'
    ims.file_format='PNG'
    ims.color_depth,ims.color_mode,ims.compression='8','RGB',15
    parts=linear.layers(exr)
    prefix=sc.view_layers[0].name+'.'
    data={}
    for label,key,channels in [('F','Noisy Image','RGBA'),('combined','Combined','RGBA'),
                         ('T','Combined_Screen','RGB'),('front','Combined_Smoke','RGB')]:
        data[label]=np.stack([parts[prefix+key+'.'+c]for c in channels],axis=-1)
        assert np.isfinite(data[label]).all()
    dest=path.with_suffix('.npz')
    np.savez(dest,**data)
    with np.load(dest)as raw:assert all(np.array_equal(raw[k],v)for k,v in data.items())
    result=dict(parts=list(parts),npz=sha(dest),source=sha(exr))
    del parts
    exr.unlink()
    return result
def capture(sc,folder,group,index,state):
    assert state['back']==1. and not state['transparent'] and state['world_sampling']=='NONE'
    layer=sc.view_layers[0]
    if len(layer.lightgroups)==0:
        for label in ('Screen','Smoke'):layer.lightgroups.add(name=label)
        sc.world.lightgroup='Screen'
        for o in sc.objects:
            if o.type in ('VOLUME','MESH','CURVE','LIGHT','CURVES','FONT'):o.lightgroup='Smoke'
        layer.update()
    assert sc.world.lightgroup=='Screen'
    state=dict(state,source={**state['source'],**{str(p.relative_to(BASE)):sha(p) for p in (SRC/'macro05.py',Path(__file__))}},
           lightgroups={o.name:o.lightgroup for o in sc.objects if o.lightgroup},environment='Screen')
    return plate05.capture(sc,folder,group.replace('_w','_direct'),index,state)
def run():
    i=sys.argv.index('--')
    folder=Path(sys.argv[i+1])
    level=sys.argv[i+2].split(':')[1]
    layer05.capture=capture
    plate05.archive=extract
    layer05.session(folder,level,sys.argv[i+3])

