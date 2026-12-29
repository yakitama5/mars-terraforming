"""旧版を一切変更せず、CPU検査のこのプロセスに限って笠を差し替える。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import assemblycheck as check
import opaline,opalineJ
from basis04 import dump,sha
folder=check.OUT/'scene04'/sys.argv[-1]
assert folder.name in [f'fit{n}'for n in range(53,60)]
folder.mkdir(exist_ok=True)
for file in ['opalineJ.py','shadeJ.py','checkJ.py','sceneJ.py','shellJ.py','opticsJ.py','surveyJ.py']:
    src=HERE/file
    target=folder/file
    if target.exists():assert sha(src)==sha(target)
    else:target.write_bytes(src.read_bytes())
dump(folder/'motion08.json',dict(sha={x:sha(HERE/x)for x in ('opaline.py','lighting.py','bindings04.py','volumes04.py','assemblycheck.py','acting.py','opalineJ.py','shadeJ.py')}))
opaline.install=opalineJ.install
portrait=check.relight
def done(shot):
    portrait(shot)
    shot.office.update()
    ob=next(o for o in shot.sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH')
    mesh=ob.evaluated_get(shot.office.depsgraph).data
    import numpy as np
    attr={}
    for k in ('Milk glass','Rolled edge','Ridge polish'):
        a=np.empty(len(mesh.vertices),'f')
        mesh.attributes[k].data.foreach_get('value',a)
        attr[k]=a
    normals=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('normal',normals.ravel())
    matrix=ob.matrix_world.inverted()@shot.study.room.matrix_world
    c,s=np.cos(np.deg2rad(38)),np.sin(np.deg2rad(38))
    rot=np.array(matrix.to_3x3())@np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]])
    normal=normals@rot
    attr['normal']=normal/np.maximum(1.e-12,np.linalg.norm(normal,axis=1,keepdims=True))
    np.savez_compressed(folder/'normals.npz',**attr)
    from sceneJ import validate
    validate(shot,ob,folder)
    print('VERIFIED body',len(normals),flush=True)
    raise SystemExit(0)
check.relight=done
check.inspect(folder)
