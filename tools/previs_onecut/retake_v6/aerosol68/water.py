"""6・7番と反射を保持し、露出する各水柱の先をまとめて分ける。"""
import hashlib
from pathlib import Path
import numpy as np
import spray
from ignition26 import membrane
from surf59 import water as seven
from . import jet


def identity():
    result=seven.identity()
    for file in (Path(__file__),Path(jet.__file__),Path(__file__).with_name('bake.py'),
                 jet.OUT/'mask.npz',jet.OUT/'result.json'):
        result['aerosol68/'+file.name]=hashlib.sha256(file.read_bytes()).hexdigest()
    return result


def install(shot):
    seven.install(shot)
    water=shot.deluge
    sheet=water.sheet
    for i,(src,axis,_) in jet.SPEC.items():
        assert np.array_equal(spray.OUTLETS[i],np.r_[src,axis])
    for x,y in zip((sheet.phase,sheet.scale,sheet.wander,sheet.life),jet.strands()):
        assert np.array_equal(x[jet.IDS].reshape(y.shape),y)
    attr=sheet.obj.data.attributes[membrane.DEAD].data
    dead=np.zeros((10,32,52,7),bool)
    attr.foreach_get('value',dead.ravel())
    dead[list(jet.PORTS),:,jet.CUT:]=True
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
    import json
    # 形状キーの前後で順序を固定する。コマをまたぐ空の候補には頂点を割り当てない。
    counts=json.loads((jet.OUT/'result.json').read_text())['frames']
    capacity=max(row[1] for row in counts.values())
    mist=shot.aerosol68=spray.Flecks(shot.sc,shot.cape.root,'Atomised streams',capacity,material)
    mesh=mist.object.data
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
    mesh.update()
    mist.show(0)


def update(shot,f):
    row=seven.update(shot,f)
    if jet.START<f<jet.END:
        d,key=jet.sample(f)
        mist=shot.aerosol68
        padding=mist.count-len(d['r'])
        def padded(key):
            a=d[key]
            return np.pad(a,((0,padding),(0,0)) if a.ndim==2 else (0,padding))
        count=mist.show(f,*(padded(k) for k in ('p','v','r','ratio')))
        row['aerosol68']=dict(count=count,mask=key,cut=jet.CUT)
    else:
        shot.aerosol68.show(f)
        row['aerosol68']=dict(count=0,cut=jet.CUT)
    shot.dawn.update()
    return row
