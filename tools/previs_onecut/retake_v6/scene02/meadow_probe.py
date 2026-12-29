"""草原の株元の分布を原板から取得する。"""
import ctypes,pathlib,sys
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from footing import get_xyz,world
from bedding import BASE
import numpy as np
import bpy
import tremor,lens
out=BASE/'meadow01'
out.mkdir(exist_ok=True)
sc=bpy.context.scene
def scan():
    tremor.calibrate(c.read(BASE/'oat05/rail.json')['chosen'])
    sc.frame_set(451)
    chosen=c.read(BASE/'blade01/clumps.json')
    print('root',lens.ROOT)
    for i,steps,n in [(0,6,12),(1,5,10)]:
        o=sc.objects[f'Steppe {i}']
        p=world(get_xyz(o.data.vertices),o)
        roots=p.reshape(-1,steps+1,2,3)[:,0].mean(1)
        d=np.linalg.norm(roots[:,:2]-lens.ROOT[:2],axis=1)
        print(o.name,len(roots),len(chosen[o.name]),o.matrix_world,flush=True)
        print('all',np.percentile(d,[0,10,50,90,100]),'old',np.percentile(d[np.isin(np.arange(len(d))//n,chosen[o.name])],[0,10,50,90,100]),'y',np.percentile(roots[:,1],[0,10,50,90,100]),'x',np.percentile(roots[:,0],[0,10,50,90,100]),flush=True)
        print('disjoint',np.percentile(np.linalg.norm(np.diff(roots[:len(roots)//n*n].reshape(-1,n,3),axis=1),axis=2),[0,50,90,100]),flush=True)
        np.save(out/f'roots{i}',roots)
if __name__=='__main__':scan()
