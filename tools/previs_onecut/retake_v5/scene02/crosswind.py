"""追走の手前でレンズが穂に当たる区間。4本の根を固定し、風下に揃えて傾ける。"""
from pathlib import Path
import math
import os
import sys
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from timing import source

V=HERE.parents[1]/'assets/v5_retake_assets'
BLEND=HERE.parents[1]/'assets/v4_retake_assets/scene02/motion01/stage.blend'
NAME='Tall oat grass • field layer at the bend 04'
START=602
END=626
MAX_ANGLE=math.radians(21.)
TAKES={True:'windPreview01',False:'windMaster01'}


def angle(t):
    def move(a,b):
        u=max(0.,min(1.,(t-a)/(b-a)))
        return u**3*(10-15*u+6*u*u)
    return MAX_ANGLE*move(source(START-1)+.5,source(611)-.5)*(1-move(source(616)+.5,source(END+1)-.5))


def plant(sc,folder,c):
    import numpy as np
    obj=sc.objects[NAME]
    graph=c.bpy.context.evaluated_depsgraph_get()
    sc.frame_set(626)
    transform=np.array(obj.matrix_world)
    assert np.allclose(transform[:3,3],[3.12979054,3.11415219,-23.99432755],rtol=0,atol=.00001)
    assert not obj.data.shape_keys and len(obj.data.vertices)==1270
    points=c.footing.get_xyz(obj.data.vertices).astype('d')
    axis=transform[:3,:3].T@np.array([.985,.173,0.])
    axis/=np.linalg.norm(axis)
    tangents=np.zeros_like(points)
    inset=np.zeros_like(points)
    stems=[slice(i,i+244)for i in (294,538,782,1026)]
    for sl in stems:
        p=points[sl]
        center=p[:2].mean(0)
        assert abs(center[2])<.0001 and p[:,2].max()>.85
        v=p-center
        tangents[sl]=np.cross(axis,v)
        inset[sl]=np.outer(v@axis,axis)-v
    # 2つの形状キーを sin(θ)、1-cos(θ) で駆動。長さを変えず、株元が回転中心。
    obj.shape_key_add(name='Root',from_mix=False)
    for name,offset,weight in [('Slipstream',tangents,math.sin),('Bow',inset,lambda a:1.-math.cos(a))]:
        key=obj.shape_key_add(name=name,from_mix=False)
        key.data.foreach_set('co',(points+offset).astype('f').ravel())
        for tick in range(math.floor(source(START-1)-1)*8,math.ceil(source(END+1)+1)*8+1):
            t=tick/8
            key.value=weight(angle(t))
            key.keyframe_insert('value',frame=t)
    anim=obj.data.shape_keys.animation_data
    curves=anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    assert len(curves)==2
    for curve in curves:
        for k in curve.keyframe_points:k.interpolation='LINEAR'
        curve.update()
    rows=[]
    # 露光の両端・中央で実際のメッシュとレンズから高さ、全長、根と画面上の通過位置を求める。
    for f in range(START-1,END+2):
        for step in (-.25,0.,.25):
            t=source(f)+step
            sc.frame_set(int(t),subframe=t%1)
            q=c.footing.get_xyz(obj.evaluated_get(graph).data.vertices).astype('d')
            assert np.array_equal(q[:294],points[:294])
            if f in (START-1,END+1):assert np.array_equal(q,points)
            drift=max(np.linalg.norm((q[s]-points[s])[:2].mean(0))for s in stems)
            def radius(p,s):return np.linalg.norm(p[s]-p[s][:2].mean(0),axis=1)
            error=max(float(abs(radius(q,s)-radius(points,s)).max())for s in stems)
            assert drift<1.e-6 and error<.00002,(f,drift,error)
            m=np.array(sc.camera.matrix_world.inverted()@obj.matrix_world)
            def view(p):
                cam=p[294:]@m[:3,:3].T+m[:3,3]
                z=-cam[:,2]
                xy=cam[:,:2]*[854,-480*16/9]*(sc.camera.data.lens/36)/z[:,None]+[427,240]
                visible=(z>.035)&(xy[:,0]>=0)&(xy[:,0]<854)&(xy[:,1]>=0)&(xy[:,1]<480)
                return dict(upper=int((visible&(xy[:,1]<240)).sum()),near_y=float(xy[visible,1].min(initial=480.)))
            rows.append(dict(frame=f,offset=step,t=t,tilt=math.degrees(angle(t)),
                    drift_mm=float(drift*1000),stretch_mm=error*1000,before=view(points),after=view(q)))
    assert all(not r['after']['upper']for r in rows),[r for r in rows if r['after']['upper']]
    c.write(folder/'wind.json',dict(script=c.digest(Path(__file__)),name=NAME,controls=[START-1,END+1],
        blades=4,first=START,last=END,samples=rows,source=c.digest(BLEND)))
    print('CHECKED',len(rows),max(r['drift_mm']for r in rows),max(r['stretch_mm']for r in rows),flush=True)


def expose(folder,mode):
    import capture as c
    import preview
    seed=c.lens.seed
    def wind(sc):
        seed(sc)
        plant(sc,folder,c)
    c.lens.seed=wind
    assert c.digest(BLEND)==c.read(V/'scene02/gate04/settings.json')['source']
    if mode=='preview':
        preview.preview(folder,f'{START-1}-{END+1}',mode)
    else:
        c.capture(c.bpy.context.scene,folder,f'{START}-{END}',mode)


def run(mode):
    assert Path(os.environ['MARS_SERIAL_LOCK'])==V/'cycles.lock' and mode in ('preview','final')
    gate='B' if mode=='preview' else 'C'
    subprocess.run(['bash',HERE.parent/'py.sh','-c',
          'import sys;sys.path.insert(0,sys.argv[1]);import printing;printing.before(sys.argv[2])',
          HERE.parent/'master',gate],check=True)
    folder=V/'scene02'/TAKES[mode=='preview']
    folder.mkdir(exist_ok=True)
    ref=folder/Path(__file__).name
    if not any((folder/'frames').glob('*.json')):shutil.copyfile(__file__,ref)
    assert ref.read_bytes()==Path(__file__).read_bytes()
    cmd=['/Applications/Blender.app/Contents/MacOS/Blender','--factory-startup','--disable-autoexec',
        '-b',BLEND,'--debug-cycles','--python-exit-code','1','-P',Path(__file__).resolve(),
        '--',folder,mode,'--cycles-device','METAL']
    with (folder/'cycles.log').open('a') as log:
        flags=set()
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)as job:
            for line in job.stdout:
                log.write(line)
                for goal in ('Path tracing on:', 'Denoising on:'):
                    if goal in line:
                        if 'Apple M5 Pro' not in line or '(Metal)'not in line:
                            job.terminate()
                            raise RuntimeError(line)
                        flags.add(goal)
                if line.startswith(('CHECKED','SHOT ','BEGIN_FRAME','Error:','Traceback','AssertionError')):
                    log.flush()
                    print(line.strip()[:205],flush=True)
                if line.startswith('SHOT '):
                    if len(flags)!=2:
                        job.terminate()
                        raise RuntimeError('Metal検査未完')
                    flags.clear()
            if job.wait():raise RuntimeError(log.name)


if __name__=='__main__':
    if '--' in sys.argv:
        folder,mode=sys.argv[sys.argv.index('--')+1:][:2]
        expose(Path(folder),mode)
    else:run(sys.argv[1])
