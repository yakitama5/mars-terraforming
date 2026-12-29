"""圧入から寄りまで投影の余白を追うため、同じ月面セットで通信後の頂点も取得する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blocks import *


def gather(sc,folder):
    hand,_,flag,*_=motion.setup(sc,folder,False)
    graph=bpy.context.evaluated_depsgraph_get()
    def vertices(ob):
        o=ob.evaluated_get(graph)
        return (eva.located(o.data,o.matrix_world)/S).astype('f')
    a={}
    for f in range(231,361):
        sc.frame_set(f)
        p=vertices(sc.objects[eva.BODY])
        for key,arr in [('visor',vertices(sc.objects[eva.GLASS])),('helmet',vertices(sc.objects[eva.SHELL])),
                        ('suit',p),('left',p[hand['Left']['ids']]),('right',p[hand['Right']['ids']]),('flag',vertices(flag))]:
            a.setdefault(key,[]).append(arr)
    np.savez(folder/'actors.npz',**{k:np.asarray(v)for k,v in a.items()})
    dump(folder/'scene.json',dict(source=sha(Path(bpy.data.filepath)),script=sha(Path(__file__)),
         actors=sha(folder/'actors.npz'),start=231,end=360,units='m'))
    print('VERIFIED actors',list(a),flush=True)


if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(ground.OUT.parent/'cycles.lock')
    folder,_=start()
    gather(lunar_stage.prepare(bpy.context.scene),folder)
