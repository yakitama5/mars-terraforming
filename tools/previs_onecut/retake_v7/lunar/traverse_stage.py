"""中盤のカメラだけを変更し、変更後のレンズと実変形後の三次元形状を照合。"""
from pathlib import Path
import runpy
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'retake_v6/life31')]
import seam31
import traverse_rail
build=seam31.setup


def coverage(stage,folder):
    import numpy as np
    import camera_trace
    import eva
    from movement06 import project,box
    from base06 import S, seal
    from topography06 import sun
    from transfer03 import array_hash
    sc = stage.sc
    graph = sc.view_layers[0].depsgraph
    before = sc.frame_current
    def vertices(item):
        ob = item.evaluated_get(graph)
        return eva.located(ob.data,ob.matrix_world)/S
    earth = vertices(stage.earth)
    module = np.vstack([vertices(c) for c in stage.lm.children_recursive
                        if c.type=='MESH' and not c.hide_render and len(c.data.vertices)])
    key = stage.flag.data.shape_keys.key_blocks[0]
    rest = np.empty((len(key.data),3),'f')
    key.data.foreach_get('co',rest.ravel())
    x,y,z = rest.T
    cloth = (x>.08)&(z>1.60)
    emblem = (x>.373)&(x<.966)&(z>1.731)&(z<2.211)
    light = sun()
    audit = []
    for f in range(179,345):
        for dt in (-.25,0.,.25):
            t = f+dt
            cam = camera_trace.sample(sc,t,0,2280)
            body = vertices(stage.body)
            visor = vertices(stage.glass)
            helmet = vertices(stage.shell)
            pack = vertices(stage.plss)
            flag = vertices(stage.flag)
            def bounds(xyz):
                return box(project(xyz,cam)).round(3).tolist()
            # 太陽中心の投影を地表高で反復補正。散乱や前景の遮蔽は画で見る。
            head = np.vstack((visor[::10],helmet[::10]))
            start = np.vstack((body[::5],head,pack[::5]))
            z0 = 0.
            for _ in range(3):
                shadow = start+((z0-start[:,2:3])/light[2])*light
                z0 = stage.field.sample(*shadow[:,:2].T,True)[:,None]
            sample = dict(time=t,lens=cam['lens_mm'],focus=cam['focus_m'],
                          aperture=cam['fstop'],exposure=cam['exposure_ev'],
                          earth=bounds(earth),module=bounds(module),suit=bounds(body),
                          plss=bounds(pack),helmet=bounds(helmet),visor=bounds(visor),
                          left=bounds(body[stage.info['Left']['ids']]),
                          right=bounds(body[stage.info['Right']['ids']]),
                          boots=bounds(body[body[:,2]<.15]),shadow=bounds(shadow),
                          cloth=bounds(flag[cloth]),emblem=bounds(flag[emblem]),
                          top=bounds(flag[z>1.60]),pole=bounds(flag[(z>1.5)&(x<.034)]))
            if dt==0.:
                sample['geometry'] = {o.name:array_hash(eva.raw(o.evaluated_get(graph).data))
                                      for o in (stage.body,stage.glass,stage.flag)}
            audit.append(sample)
    sc.frame_set(before)
    seal(folder/'projection.json',dict(first=179,last=344,samples=audit,
         counts=dict(earth=len(earth),module=len(module),cloth=int(cloth.sum()),
                     emblem=int(emblem.sum()),shadow=len(start))))
    print('VERIFIED projections',len(audit),flush=True)


def configure(original,entry):
    scope=build(original,entry)
    import lunar_rail
    traverse_rail.use(lunar_rail)
    attach=seam31.attach
    actors=[]
    def remember(stage,t,folder):
        attach(stage,t,folder)
        actors.append(stage)
    seam31.attach=remember
    install=lunar_rail.install
    def inspect(sc,folder,cam,flag):
        install(sc,folder,cam,flag)
        coverage(actors[0],folder)
    lunar_rail.install=inspect
    unit=scope[entry]
    signature=unit.signature
    def include(*paths):
        return signature(*paths,HERE/'traverse_stage.py',HERE/'traverse_run.py',HERE/'traverse_rail.py')
    unit.signature=include
    return scope


seam31.setup=configure
runpy.run_path(str(HERE/'stage.py'))
