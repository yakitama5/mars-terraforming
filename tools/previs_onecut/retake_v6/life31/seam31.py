"""原版の手と動作を照合し、補修後の月面 F360 と引き継ぎ F0 を同じ座標で保存。"""
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent


def attach(stage,t,folder):
    import eva
    import pack
    from base06 import mat,read,sha,seal
    from transfer03 import array_hash
    import deposit
    sc=stage.sc
    old=sc.frame_current
    sc.frame_set(t)
    layer=sc.view_layers[0]
    layer.update()
    body=stage.body
    before=eva.raw(body.evaluated_get(layer.depsgraph).data)
    base=read(deposit.OUT/'masterV6_01/frames/0360.json')['body']['geometry'][body.name]
    assert array_hash(before)==base['geometry']
    gear,indices=pack.fit(body)
    stage.plss=gear
    sc.frame_set(t)
    layer.update()
    after=eva.raw(body.evaluated_get(layer.depsgraph).data)
    fixed=np.ones(len(before),dtype=bool)
    fixed[indices]=False
    assert np.array_equal(before[fixed],after[fixed])
    def sample(obj):
        e=obj.evaluated_get(layer.depsgraph)
        return dict(world=mat(e.matrix_world),geometry=array_hash(eva.raw(e.data)))
    state={ob.name:sample(ob)for ob in (body,gear,stage.glass,stage.shell,stage.flag)}
    assert state[body.name]['world']==base['world']==state[gear.name]['world']
    receipt=dict(original=base['geometry'],objects=state,unchanged=int(fixed.sum()),
                 source=sha(HERE/'pack.py'),triangles=len(gear.data.polygons)*2)
    seal(folder/'plss.json',receipt)
    peer=folder.parents[1]/('scene06' if t==0 else 'scene07')/folder.name/'plss.json'
    if peer.exists():assert read(peer)==receipt
    sc.frame_set(old)
    print('VERIFIED PLSS',t,len(indices),len(gear.data.vertices),flush=True)


def setup(original,entry):
    script,marker,tail=original.read_text().partition('\n'+entry+'.run(folder,*args)')
    assert marker and not tail.strip()
    scope={'__file__':str(original),'__name__':'plss_'+entry}
    exec(compile(script,str(original),'exec'),scope)
    return scope
