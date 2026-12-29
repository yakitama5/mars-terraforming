"""C/01への適用と半ステップでの経路収束、元Glass関数との照合。"""
import sys,os,subprocess
from arc import *

def original(row):
    # v3の式はそのまま読み、Blenderのカメラだけを記録済の投影値に置き換える。
    import types
    from response import glare
    sys.modules['bpy']=types.ModuleType('bpy')
    import optical_flare
    N=types.SimpleNamespace
    src=row['vfx']['front']['flare']
    u,v=src['source_xy']
    class Camera:
        def inverted(self):
            return self
        def __matmul__(self,p):
            return p
    class Point:
        z=-1.
        def __getitem__(self,s):
            return (u-.5,(.5-v)*9/16)[s]
    obj=object.__new__(optical_flare.Glass)
    obj.sc=N(camera=N(matrix_world=Camera(),data=N(lens=1.,sensor_width=1.)))
    obj.screen=N(pixels=N(foreach_set=lambda x:None),update=lambda:None)
    obj.x=((np.arange(W,dtype='f')+.5)-.5*W)/W
    obj.y=((np.arange(H,dtype='f')+.5)-.5*H)[:,None]/W
    obj.pixels=np.ones((H,W,4),'f')
    obj.update(N(matrix_world=N(translation=Point())),src['power'])
    assert np.array_equal(obj.pixels[::-1,:,:3],glare(row))


if __name__=='__main__' and sys.argv[1:]==['grid']:
    from path import trace
    paths=json.loads((OUT/'paths.json').read_text())
    tests={}
    for f in range(724,740):
        row=json.loads((MASTER/f'{f:04}.json').read_text())
        original(row)
        if f in (724,728,729,730,732,735,739):
            fine=trace(f,769,.01)
            tests[f]=abs(paths[str(f)]['transmission']-fine['transmission'])
    print('193 vs 769',tests,flush=True)
    (OUT/'refinement.json').write_text(json.dumps(tests,indent=2))
elif __name__=='__main__':
    import cv2
    python='/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13'
    subprocess.run([python,'-B',__file__,'grid'],check=True,env={k:v for k,v in os.environ.items() if k!='PYTHONPATH'})
    crops=[]
    for f in range(715,748):
        row=json.loads((MASTER/f'{f:04}.json').read_text())
        a=cv2.imread(str(V/f'C/01/plates/{row["G"]:04}.png'))
        b,info=apply(a,f,row)
        if f<724 or f>=740:assert a is b
        else:
            assert info.items()>=power(row,info['path']).items()
            x,y=np.rint(np.array(info['path']['uv'])*[W,H]).astype(int)
            assert info['gray']==[float(cv2.cvtColor(c[y-16:y+16,x-16:x+16],cv2.COLOR_BGR2GRAY).mean()) for c in (a,b)]
        if 727<=f<=731:crops.append(np.hstack([c[140:400,70:430] for c in (a,b)]))
    assert cv2.imwrite(str(OUT/'excerpt.png'),np.vstack(crops))
    print('F715..747 OK')
