"""CPUで書斎と手の組立を測り、評価後の爪属性と距離の誤差を検証。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import assemblycheck as check
import acting09 as acting
import numpy as np
from frame04 import BODY
from desk_check import coords,faces
from basis04 import dump,sha

folder=check.OUT/'scene04'/sys.argv[-1]
assert folder.name.startswith('motion09room')
folder.mkdir(exist_ok=True)
from ready09 import await_input
await_input(0)
dump(folder/'motion08.json',dict(inputs=sha(Path(__file__).with_name('input09.json'))))
sources=['assembly09.py','input09.json','ready09.py','release09.py','repose08.py','bindings04.py','volumes04.py','lighting.py','assemblycheck.py','guide04.py','guide_blade.py','ready07.py','ferrule.py','candidate.py','acting09.py','fingertip.py','turnback09.py','studio.py','compass04.py','opaline.py','opalineJ.py','shadeJ.py']
dump(folder/'nail_probe.json',{str(x.name):sha(x)for x in [*(Path(__file__).parent/key for key in sources),folder.parent/'turnbackF.npz']})
def start(shot):
    acting.performance(shot)
    origin=check.frame04.mesh_probe
    def sample(sh,f):
        if f==270:
            extra={}
            for tick in (280,285,286,287):
                sh.sc.frame_set(tick)
                sh.office.update()
                extra[tick]=origin(sh,tick)
            dump(folder/'transfer.json',extra)
            sh.sc.frame_set(f)
            sh.office.update()
        out=origin(sh,f)
        if f not in (230,270,290,307,325,350):return out
        obj=sh.sc.objects[BODY].evaluated_get(sh.office.depsgraph)
        mesh=obj.data
        p=coords(mesh,obj.matrix_world)
        t=faces(mesh)
        uv=np.empty((len(p),3),'f')
        mesh.attributes['Plate coords'].data.foreach_get('vector',uv.ravel())
        np.savez(folder/f'{f}.npz',xyz=p,tri=t,nails=uv)
        return out
    check.frame04.mesh_probe=sample
check.performance=start
check.inspect(folder)
