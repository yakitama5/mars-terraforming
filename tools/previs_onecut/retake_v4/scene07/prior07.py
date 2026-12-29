"""承認された金面と周辺を前後16フレーム、サブフレームで追跡。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base07 import *
import bpy,shoot06 as lunar,relocate06 as check,camera_trace,camera_c1 as c1,numpy as np
assert Path(lunar.__file__)==SRC6/'shoot06.py'
def load(folder):
    h,d=verify()
    meta=read(CACHE/'input.json')
    assert meta['inputs']==d and meta['clock']==h['global_last_frame']
    for k,v in {**meta['source'],**meta['code']}.items():assert sha(BASE/k)==v,k
    stage,lens=bridge06.restore_guard(bpy.context.scene,folder/'guard',h)
    return h,stage,lens
def match(stage,lens,h,folder,name):
    sc=stage.sc
    inputs=read(PRIOR/'relocated/phase.json')
    world=read(PRIOR/'relocated/world.json')
    sc.frame_set(0)
    graph=bpy.context.evaluated_depsgraph_get()
    current=check.inventory(stage,graph)
    counts={}
    def keep(key,a,b):
        assert json.loads(json.dumps(a,default=lambda v:v.item()))==b,(key,str(check.compare(a,b))[:234])
        counts[key]=counts.get(key,0)+1
    for k,r in world.items():
        if k=='objects':keep('origin_objects',{o:current[k][o]for o in r},r)
        else:keep('inventory_'+k,current[k],r)
    signature0=[]
    labels=[stage.arm,stage.body,stage.head,stage.shell,stage.glass,stage.flag,stage.post,stage.earth,stage.lm,stage.light,stage.core,stage.small]
    for i,s in enumerate(inputs['poses']):
        f=(i-128)/8
        assert f==s['relative']
        a=camera_trace.sample(sc,f,0,F0)
        for k in ['frame','time_s']:a.pop(k)
        keep('camera',a,s['camera'])
        graph=sc.view_layers[0].depsgraph
        arm=stage.arm.evaluated_get(graph)
        actual={o.name:check.describe(o,graph)for o in labels}
        keep('objects',actual,s['objects'])
        bones={b.name:mat(arm.matrix_world@b.matrix)for b in arm.pose.bones}
        keep('skeleton',bones,s['bones'])
        assert len(bones)==65
        geo={o.name:check.capture_geometry(o,graph)for o in (stage.glass,stage.body,stage.flag,stage.core)}
        keep('geometry',geo,s['geometry'])
        shapes={o.name:{x.name:x.value for x in o.data.shape_keys.key_blocks}for o in labels if getattr(o.data,'shape_keys',None)}
        keep('shapes',shapes,s['shapes'])
        keep('sun',[stage.light.data.energy,stage.light.data.angle,*stage.light.data.color],s['sun'])
        keep('target',check.gaze(a,stage.glass.evaluated_get(graph)),s['target'])
        keep('grains',stage.debris.c.count(360+f),s['gone'])
        if f==int(f):keep('sensor',lens.update(360+int(f),'main'),inputs['discrete'][str(360+int(f))])
        signature0.append(dict(t=f,body=c1.fingerprint(bones),objects=c1.fingerprint(actual),geometry=c1.fingerprint(geo),camera=c1.fingerprint(a)))
    patch=read(folder/'guard/handles.json')
    real=c1.measured(c1.controls(sc.camera),0,.125,30,patch['terminal'])
    assert real['rates']==h['actual_one_sided'] and not any(real['delta'].values())
    sc.frame_set(0)
    seal(folder/(name+'.json'),dict(count=counts,world=sha(PRIOR/'relocated/world.json'),phase=sha(PRIOR/'relocated/phase.json'),
            rows=signature0,source=sha(PRIOR/'handoff.json'),rates=real['rates'],deltas=real['delta']))
    print('VERIFIED transfer',name,counts,flush=True)
if __name__=='__main__':
    folder,args=start()
    h,stage,lens=load(folder)
    match(stage,lens,h,folder,'alone')
    seal(folder/'modules.json',code())

