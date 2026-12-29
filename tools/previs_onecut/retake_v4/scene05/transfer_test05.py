"""移動光路の時刻転写のみを別起動で検査。新しい演技も月面レンダーも行わない。"""
import sys,fcntl
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bridge05 import *
DIRECTORY=TAKE/'proof'
def check(folder):
    import bpy
    from plate05 import empty
    import numpy as np,camera_trace
    from transfer03 import array_hash
    sc=empty('Transfer test',1280,720)
    h=dict(terminal=read(TAKE/'outgoing.json')['terminal'],actual_one_sided=read(TAKE/'outgoing.json')['post']['rates'],
           smoke=dict(guard_sha256=sha(LAB/'guard.json')))
    restore_guard(sc,folder,h)
    handler=front(sc,h)
    rows=[]
    for t in [*range(-16,17),-2,0,1,0,-2,-16,16]:
        src=read(LAB/f'survey_b/{t+END:04}.json')['state']
        cam=camera_trace.sample(sc,t,0,2315)
        effects=step(sc,handler,t)
        assert src['front']==effects,(t,[k for k,v in effects.items()if src['front'].get(k)!=v])
        test={}
        for sample in src['components']:
            o=sc.objects[sample['name']]
            assert (not o.hide_render)==sample['visible']
            if not sample['visible']:continue
            obj=o.evaluated_get(sc.view_layers[0].depsgraph)
            assert [list(v)for v in obj.matrix_world]==sample['matrix'],(t,o.name)
            test[o.name]=array_hash(np.array(obj.matrix_world))
            if 'power'in sample:assert obj.data.energy==sample['power']and list(obj.data.color)==sample['rgb']
            if 'file'in sample:assert Path(obj.data.filepath).name==sample['file']
            if 'sha'in sample:
                coords=np.empty(len(obj.data.vertices)*3,'f')
                values=[]
                for shape in o.data.shape_keys.key_blocks:
                    shape.data.foreach_get('co',coords)
                    values.append(array_hash(coords))
                assert values==sample['sha']
        grainfield,params=grain(t,1280,720)
        rgba=np.ones((720,1280,4),'f');rgba[:,:,:3]=grainfield[:,:,None]
        stamp=array_hash(rgba)
        if t<=0:
            data=read(TAKE/f'frames/{END+t:04}.json')
            assert stamp==data['vfx']['film']['hash']
            assert all(data['evaluated'][k]==v for k,v in test.items())
        assert cam['global_time_s']==(2314+t)/30
        rows.append(dict(t=t,G=2315+t,n=360+t,f=263+t,time=cam['global_time_s'],components=test,
                    state=effects,film=params,hash=stamp,reference=sha(LAB/f'survey_b/{t+END:04}.json')))
    seal(folder/'transfer.json',dict(rows=rows,guard=sha(folder/'guard.json'),code=sha(Path(__file__)),bridge=sha(SRC/'bridge05.py')))
    print('VERIFIED transfer',len(rows),flush=True)
if __name__=='__main__':
    if '--'in sys.argv:check(Path(sys.argv[sys.argv.index('--')+1]))
    else:
        import launch04
        assert sha(LAND)==read(TAKE/'approved.json')['land']
        with (HERE/'render.lock').open('a')as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            launch04.LOCAL=SRC
            launch04.work('transfer_test05',LAND,DIRECTORY,[])
