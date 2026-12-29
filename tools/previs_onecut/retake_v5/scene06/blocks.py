"""実際の着陸船・旗・ヘルメット・手袋を同じ局所座標に取り出し候補カメラで再投影する。"""
from pathlib import Path
import sys,os
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ground
ground.use()
import bpy
import numpy as np
import movement06 as motion, touch06, rig06, lunar_stage, eva
from base06 import start, dump, sha, S
for m in [motion,touch06,rig06]:m.DIR=ground.DIR


def inspect(sc,folder):
    hand,subs,flag,*rest=motion.setup(sc,folder,False)
    root=sc.objects['Selenographic datum']
    assert np.allclose(root.scale,[S]*3)
    print('STEP datum',root.name,root.scale[:],flush=True)
    lm=sc.objects['LM']
    lm.location=(*lunar_stage.LM,.017)
    me=sc.objects['Strut 1'].data
    p=eva.raw(me)
    u=np.clip((p[:,0]-.83)/.40,0.,1.)
    p[:,2]+=.14*(u*u*(3.-2.*u))*(p[:,2]<.16)
    me.vertices.foreach_set('co',p.ravel())
    me.update()
    lm.parent=root
    sc.view_layers[0].update()
    sc.frame_set(143)
    graph=bpy.context.evaluated_depsgraph_get()
    models={}
    def vertices(ob):
        o=ob.evaluated_get(graph)
        return eva.located(o.data,o.matrix_world)/S
    for part in lm.children_recursive:
        if part.type!='MESH' or part.hide_render:continue
        models[part.name]=vertices(part).astype('f')
    print('VERIFIED LM',len(models),sum(len(p)for p in models.values()),flush=True)
    np.savez(folder/'lm.npz',**models)
    a={}
    for frame in range(103,231):
        sc.frame_set(frame)
        p=vertices(sc.objects[eva.BODY])
        for tag,area in [('visor',vertices(sc.objects[eva.GLASS])),('helmet',vertices(sc.objects[eva.SHELL])),
            ('suit',p),('left',p[hand['Left']['ids']]),('right',p[hand['Right']['ids']]),('flag',vertices(flag))]:
            if frame==143:print('STEP',tag,len(area),area.min(0),area.max(0),flush=True)
            a.setdefault(tag,[]).append(area.astype('f'))
    np.savez(folder/'actors.npz',**{k:np.asarray(v)for k,v in a.items()})
    dump(folder/'scene.json',dict(source=sha(Path(bpy.data.filepath)),script=sha(Path(__file__)),
         lander=sha(folder/'lm.npz'),actors=sha(folder/'actors.npz'),start=103,end=230,units='m'))
    print('VERIFIED actors',list(a),flush=True)


if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(ground.OUT.parent/'cycles.lock')
    folder,_=start()
    inspect(lunar_stage.prepare(bpy.context.scene),folder)
