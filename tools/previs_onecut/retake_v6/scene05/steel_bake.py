"""steel_geometry.py、steel_tracks.pyをBlender背景で実行してから同梱Pythonでこの処理を実行する。"""
from pathlib import Path
import numpy as np
import steel_native
import json,sys,subprocess,hashlib
from contextlib import ExitStack

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'assets/v6_retake_assets/scene05/steel01'
OLD=OUT.parent/'deluge01'
GEO=json.loads((OUT/'geometry.json').read_text())
NAMES=('primary','secondary','rebound','incident')

def pack():
    ports=np.load(OUT/'ports.npy')[:,:3]
    with ExitStack() as stack:
        files=[stack.enter_context((OUT/f'tree{j}.bin').open('wb')) for j in range(4)]
        for index,info in enumerate(GEO):
            with np.load(OUT/f'mesh{index}.npz') as data:
                t=data['tri']
                rows=np.empty((len(t),12),'f')
                rows[:,:9]=t.reshape(-1,9)
                ix=rows.view('i')
                ix[:,9]=index
                ix[:,10]=data['ids']
                ix[:,11]=-1
                group=info['group']-4
                if index in (83,101,131):
                    group=2
                    ix[:,11]=np.linalg.norm(t.mean(axis=1)[:,None,:]-ports,axis=2).argmin(1)
                if info['name']=='Pad_DeckTop':group=3
                rows.tofile(files[group])
    np.load(OUT/'height.npy').tofile(OUT/'lift.bin')
    np.load(OUT/'tracks.npy').tofile(OUT/'tracks.bin')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def first(arr):
    # 同一粒・同一放出周期の最初の接触。入射時の接触は床からの再放出に優先。
    key=arr[:,0]*1024+arr[:,1].round(5)
    order=np.lexsort((arr[:,2],key))
    idx=order[np.r_[True,np.diff(key[order])>1.e-4]] if len(order) else []
    return arr[idx]

def merge():
    q=np.load(OUT/'tracks.npy')
    h=np.fromfile(OUT/'result.bin').reshape(-1,7)
    assert len(h)==len(q)
    arrays={}
    old=np.load(OLD/'contacts.npz')
    for k,name in enumerate(NAMES):
        hit=(q[:,2]==k)&(h[:,0]>=0)
        rows=np.column_stack([q[hit,:2],h[hit,:6],q[hit,2]])
        gate=(q[:,2]==k)&(h[:,6]>=0)
        arrays[name+'_gate']=first(np.column_stack([q[gate,:2],h[gate,6]]))
        arrays[name]=first(np.vstack([rows,old[name]]))
        print(name,'raw',int(hit.sum()),'gate',int(gate.sum()),'merged',len(arrays[name]))
    arrays['rebound']=first(np.vstack([arrays['incident'],arrays['rebound']]))
    np.savez_compressed(OUT/'contacts.npz',**arrays)
    meta=json.loads((OLD/'contacts.json').read_text())
    meta.update(inputs={p.name:sha(p) for p in HERE.glob('steel*.py')},table=sha(OUT/'contacts.npz'),
                count={k:len(v) for k,v in arrays.items()},geometry=sha(OUT/'geometry.json'),
                mesh=GEO,arm_table=sha(OLD/'contacts.npz'),gate_columns=['id','birth_F','opening_F'])
    meta['parts']+= [[p['name'] for p in GEO]]*2
    (OUT/'contacts.json').write_text(json.dumps(meta,indent=1))
    print('VERIFIED',meta['count'],flush=True)

if __name__=='__main__':
    if 'merge' not in sys.argv:
        steel_native.build(OUT)
        pack()
        subprocess.run([str(OUT/'sweep')],cwd=OUT,check=True)
    merge()
