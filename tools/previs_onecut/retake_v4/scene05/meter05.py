"""前後の時刻、投影、拘束とレンズの離隔を実評価で照合。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from orbit05 import *
import transfer04
def check(shot,folder):
    rows,names,samples=transfer04.measure(shot,LAST/'transfer02',True)
    dump(folder/'entry.json',rows)
    assert sha(folder/'entry.json')==sha(LAST/'transfer02/native.json')
    A=np.load(LAST/'transfer02/kinematics.npz')
    assert list(A['names'])==names
    for k,v in samples.items():assert np.array_equal(v,A[k]),k
    B=np.load(LAST/'qa/intervals.npz')
    assert np.array_equal(B['active_pair'],samples['visible'][:-1]&samples['visible'][1:])
    dump(folder/'entry_check.json',dict(rig=names,guard=sha(folder/'entry.json'),NPZ=sha(LAST/'transfer02/kinematics.npz'),intervals=sha(LAST/'qa/intervals.npz'),active_count=int(B['active_pair'].sum())))
    print('VERIFIED K636',len(names),flush=True)
def run(sc,folder):
    shot,state=link.inherit(sc,folder,LAST)
    seal(folder/'previous.json',state)
    print('STEP INHERIT',len(state['actions']),flush=True)
    bake(shot,folder)
    timing(shot)
    print('STEP BAKED',flush=True)
    check(shot,folder)
    from equipment05 import sweep
    sweep(shot,folder)
if __name__=='__main__':run(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
