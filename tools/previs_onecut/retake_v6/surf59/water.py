"""6番と床の反射を保持し、7番の水柱の先だけを分ける。"""
import hashlib
from pathlib import Path
import numpy as np
import spray
from ignition26 import membrane
from spindrift52 import water as six
from . import jet


def identity():
    result=six.identity()
    for file in (Path(__file__),Path(jet.__file__),Path(__file__).with_name('bake.py'),
                 jet.OUT/'mask.npz',jet.OUT/'result.json'):
        result['surf59/'+file.name]=hashlib.sha256(file.read_bytes()).hexdigest()
    return result


def install(shot):
    six.install(shot)
    water=shot.deluge
    sheet=water.sheet
    assert np.array_equal(spray.OUTLETS[7],np.r_[jet.ORIGIN,jet.AXIS])
    for x,y in zip((sheet.phase,sheet.scale,sheet.wander,sheet.life),jet.strands()):
        assert np.array_equal(x[224:256].reshape(y.shape),y)
    attr=sheet.obj.data.attributes[membrane.DEAD].data
    dead=np.zeros((10,32,52,7),bool)
    attr.foreach_get('value',dead.ravel())
    dead[7,:,jet.CUT:]=True
    attr.foreach_set('value',dead.ravel())
    sheet.obj.data.update()
    # 断面の中心を変えず、既存の接触処理と共通の形状キーに渡す。
    original=spray.animate
    def animate(obj,n,p,v):
        if obj is sheet.obj:
            p,v=jet.trim(p,v)
        return original(obj,n,p,v)
    spray.animate=animate
    material=shot.torrent39[0].object.data.materials[0]
    mist=shot.surf59=spray.Flecks(shot.sc,shot.cape.root,'Seven | shear spray',jet.COUNT,material)
    mesh=mist.object.data
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
    mesh.update()
    mist.show(0)


def update(shot,f):
    row=six.update(shot,f)
    if jet.START<f<jet.END:
        d,key=jet.sample(f)
        count=shot.surf59.show(f,d['p'],d['v'],d['r'],d['ratio'])
        row['port7']=dict(count=count,mask=key,cut=jet.CUT)
    else:
        shot.surf59.show(f)
        row['port7']=dict(count=0,cut=jet.CUT)
    shot.dawn.update()
    return row
