"""6番の口元は残し、離れた水塊と反射を同じフレームで評価する。"""
import hashlib
from pathlib import Path
import numpy as np
import bpy
import spray
from materials import Shader
from ignition26 import membrane
from . import jet


def identity():
    files=[Path(__file__),Path(jet.__file__),jet.OUT/'mask.npz',jet.OUT/'result.json',
           jet.OUT.parent/'tripo26/manifolds.npy',Path(__file__).with_name('bake.py')]
    result={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    for p in [Path(jet.parent.__file__),Path(jet.parent.__file__).with_name("water.py"),jet.parent.OUT/'mask.npz']:
        result['torrent39/'+p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return result


from torrent39.water import surface


def install(shot):
    sheet=shot.deluge.sheet.obj
    membrane.build(sheet)
    dead=np.zeros((10,32,52,7),bool)
    dead[6,:,1:]=True
    assert len(sheet.data.polygons)==dead.size
    sheet.data.attributes[membrane.DEAD].data.foreach_set('value',dead.ravel())
    sheet.data.update()
    mat=shot.deluge.water.copy()
    mat.name='Six | entrained air'
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    Shader(mat.node_tree).set(node,Base_Color=(.57,.721,.84),Roughness=.129,Metallic=0.,
                              Transmission_Weight=.36,IOR=1.333,Coat_Weight=.35)
    beads=spray.Flecks(shot.sc,shot.cape.root,'Six | pressure and rebound',jet.COUNT,mat)
    mesh=beads.object.data
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
    mesh.update()
    beads.show(0)
    shot.torrent39=(beads,*surface(shot))


def update(shot,f):
    beads,center,power,time=shot.torrent39
    obj=shot.deluge.fan.obj
    mesh=obj.data
    # F410以降も前回の撮影で残った他口の削除属性を引き継がない。
    dead=np.zeros((10,120,26),bool)
    attr=mesh.attributes[membrane.DEAD].data
    if jet.START<=f<=jet.flow.END:
        attr.foreach_get('value',dead.ravel())
    dead[6]=True
    attr.foreach_set('value',dead.ravel())
    mesh.update()
    time.default_value=(f-jet.START)/30.
    power.default_value=0.
    for socket in center.inputs:socket.default_value=0.
    if not jet.START<f<jet.END:
        beads.show(f)
        shot.dawn.update()
        return dict(splashes=52,count=0)
    d,signature=jet.sample(f)
    count=beads.show(f,d['p'],d['v'],d['r'],d['ratio'])
    active=(d['r']>0)&d['hit']
    # 波は着水時の入射粒で評価。分裂数で中心と波高を変えない。
    d,_=jet.parent.sample(f)
    near=(d['r']>0)&d['hit']&(d['age']-d['time']<.16)
    if near.any():
        xy=np.median(d['landing_point'][near],axis=0)
        for socket,val in zip(center.inputs,xy):socket.default_value=float(val)
        power.default_value=float(jet.flow.smooth(np.sum(d['r'][near]**2)/.064))
    shot.dawn.update()
    return dict(splashes=52,count=count,rebound=int(active.sum()),mask=signature,
                center=[s.default_value for s in center.inputs],wave=power.default_value,
                removed=int(dead.sum()))
