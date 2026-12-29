"""逆順・再開向けの前処理。非表示や消灯状態からの復元後に依存グラフを確定する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mist06,mist128_06
from mist06 import *
folder,args=start()
kind,seq=args
source=HOME/'atmosphere01'
def compare(a,b,path=''):
    if isinstance(a,dict)and isinstance(b,dict):
        return [z for k in sorted(set(a)|set(b))for z in compare(a.get(k),b.get(k),path+'/'+str(k))]
    if a!=b:return [[path,a,b]]
    return []
def confirm(sc,holder,t,transfer):
    target=read(source/f'front/{t:04}.json')['state']
    rows=[]
    for n in range(2):
        camera_trace.sample(sc,t,0,G0)
        effects=bridge05.step(sc,holder,t)
        sc.view_layers[0].update()
        matrices={o.name:array_hash(np.array(o.evaluated_get(sc.view_layers[0].depsgraph).matrix_world))for o in holder.ash.root.children_recursive if not o.hide_render}
        changed=compare(effects,target['front'])
        diff=compare(matrices,{k:v['matrix']for k,v in target['objects'].items()})
        rows.append(dict(n=n,affects=changed,matrices=diff))
        print('STEP restore',t,n,str(changed)[:300],str(diff)[:300],flush=True)
    dump(folder/f'restore_{kind}_{t}.json',dict(checks=rows,code=sha(Path(__file__)),source=sha(source/f'front/{t:04}.json')))
    state=original(sc,holder,t,transfer)
    assert state==target,compare(state,target)[:2]
    return state
original=mist06.signal
runner=mist128_06 if '128'in folder.name else mist06
runner.signal=confirm
runner.run(folder,kind,seq)
