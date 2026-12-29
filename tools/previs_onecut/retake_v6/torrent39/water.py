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
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def surface(shot):
    # 台座座標で着水域だけ既存の濡れ面に短い波を重ねる。
    mat=shot.sc.objects['Pad_DeckTop'].active_material
    s=Shader(mat.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    old=p.inputs['Coat Normal'].links[0].from_socket
    xy=s.node('TexCoord',object=shot.cape.root).outputs['Object']
    center=s.node('CombineXYZ')
    power=s.value('Local impact density',0.)
    time=s.value('Local wave time',0.)
    loc=s.vec('SUBTRACT',xy,center.outputs[0])
    radius=s.vec('DISTANCE',s.vec('MULTIPLY',loc,(.73,1.,1.)),(0.,0.,0.))
    turbulence=s.noise(s.plus(loc,s.scale((-.46,-.69,.23),time)),6.8,3,.59,.35)
    field=s.add(radius,s.mul(.18,turbulence))
    phase=s.add(s.mul(32.,field),s.mul(-24.,time))
    rings=s.calc('SINE',phase)
    local=s.mul(power,s.range(field,.32,1.46,1.,0.))
    bump=s.node('Bump')
    s.set(bump,Strength=s.mul(.74,local),Height=s.add(turbulence,s.mul(.23,rings)),
          Distance=.025,Normal=old)
    rough=p.inputs['Coat Roughness'].links[0].from_socket
    s.set(p,Coat_Normal=bump.outputs[0],Coat_Roughness=s.mix(local,rough,s.range(turbulence,.22,.82,.036,.19)))
    return center,power,time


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
        return dict(count=0)
    d,signature=jet.sample(f)
    count=beads.show(f,d['p'],d['v'],d['r'],d['ratio'])
    active=(d['r']>0)&d['hit']
    near=active&(d['age']-d['time']<.16)
    if near.any():
        xy=np.median(d['landing_point'][near],axis=0)
        for socket,val in zip(center.inputs,xy):socket.default_value=float(val)
        power.default_value=float(jet.flow.smooth(np.sum(d['r'][near]**2)/.064))
    shot.dawn.update()
    return dict(count=count,rebound=int(active.sum()),mask=signature,
                center=[s.default_value for s in center.inputs],wave=power.default_value,
                removed=int(dead.sum()))
