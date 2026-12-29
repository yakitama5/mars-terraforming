"""追加の飛沫を原板と同じ露光で撮る。原板・カメラ・時計・噴炎に変更を加えない。"""
from pathlib import Path
import sys
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'scene05'),str(HERE)]
import measured as base
# 旧版のロード中に scene02 が検索順の先頭に加わるので水膜用の実装を指定する。
sys.path[:0]=[str(HERE),str(HERE.parent)]
import flow
import ribbon
from spray21 import clearance
import spray

assert Path(base.__file__).resolve()==HERE.parent/'scene05/measured.py'
for module in (clearance,flow,ribbon):
    assert Path(module.__file__).resolve().parent==HERE,module.__file__
assert Path(spray.__file__).resolve()==HERE.parents[1]/'v3/spray.py'
old_shoot=base.driver.shoot
normal_seal=base.seal
NAME='Remaining water fraction'


def setup(shot):
    water=shot.deluge
    assert np.array_equal(spray.OUTLETS[list(flow.PORTS)],flow.NOZZLE)
    assert np.allclose(water.fan.phase[list(flow.PORTS),0,0],flow.PHASE)
    mesh=water.fan.obj.data
    attr=mesh.attributes.new(name=NAME,type='FLOAT',domain='POINT')
    assert len(attr.data)==10*121*27
    material=mesh.materials[0]
    nodes=material.node_tree.nodes
    links=material.node_tree.links
    target=next(n for n in nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output)
    surface=target.inputs['Surface']
    source=surface.links[0].from_socket
    fraction=nodes.new('ShaderNodeAttribute')
    fraction.attribute_type='GEOMETRY'
    fraction.attribute_name=attr.name
    gate=nodes.new('ShaderNodeMixShader')
    gate.label='Liquid fraction along the breakup front'
    links.new(fraction.outputs['Fac'],gate.inputs[0])
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0],gate.inputs[1])
    links.new(source,gate.inputs[2])
    links.new(gate.outputs[0],surface)
    material=water.water.copy()
    material.name='Atomised water at the lip'
    node=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Metallic'].default_value=0.
    node.inputs['Roughness'].default_value=.134
    node.inputs['Transmission Weight'].default_value=.275
    node.inputs['IOR'].default_value=1.333
    node.inputs['Base Color'].default_value=(.603,.763,.882,1.)
    drops=spray.Flecks(shot.sc,shot.cape.root,'Film breakup and rebound',2*flow.SAMPLES,material)
    drops.object.data.polygons.foreach_set('use_smooth',np.ones(len(drops.object.data.polygons),bool))
    drops.object.data.update()
    assert drops.object.parent==water.fan.obj.parent
    return drops


def expose(shot,group,f):
    assert not shot.preview and group=='frames' and flow.START<=f<=flow.END
    row=base.update(shot,group,f)
    obj=shot.deluge.fan.obj
    assert not obj.hide_render and not obj.hide_viewport
    points,velocity,coverage=ribbon.expose(f,shot.deluge.fan)
    obj.data.attributes[NAME].data.foreach_set('value',coverage.astype('f'))
    spray.animate(obj,f,points,velocity)
    d=flow.drops(f)
    radius=clearance.radii(f,d)
    visible=radius>0
    if visible.any():
        count=shot.tails.show(f,d['p'],d['v'],radius,d['ratio'])
    else:count=shot.tails.show(f)
    assert count==int(visible.sum())
    shot.dawn.update()
    row['additional_water']=dict(count=count,splash=int(np.sum(visible&d['hit'])),
         channels=[int(np.sum(visible&(d['port']==k)))for k in flow.PORTS],
         mask=str(clearance.signature(d)),weight=flow.transition(f),
         fluid=base.blast.array_hash(points.astype('f')),speed=base.blast.array_hash(velocity.astype('f')),
         coverage=base.blast.array_hash(coverage.astype('f')),radii=base.blast.array_hash(radius.astype('f')))
    return row


def install(shot,folder,spec):
    shot.tails=setup(shot)
    base.driver.update=expose
    old_shoot(shot,folder,spec)


def provenance(path,record):
    if path.name=='negative.json':
        files=[HERE/(name+'.py')for name in ['measured','launch','flow','landing','clearance','ribbon']]
        record=dict(record,addition={p.name:base.sha(p)for p in files},
                clearance=base.sha(clearance.OUT/'mask.npz'),supply=base.sha(Path(spray.__file__)))
    return normal_seal(path,record)


if __name__=='__main__':
    index=sys.argv.index('--')
    base.seal=provenance
    base.driver.shoot=install
    base.run(Path(sys.argv[index+1]),sys.argv[index+2])
