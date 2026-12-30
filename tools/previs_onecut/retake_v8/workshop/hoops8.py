"""実寸の3D縦通材を使い継手・紙・主軸と光学の対応を確認する。"""
from pathlib import Path
from types import SimpleNamespace
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench8 import small_room, inserted, frame, ref, load, write, OUT
from camera8 import Aperture
from lift8 import START,STOP,BOUNCE,Lift
from erection import Erection, CLOSURES
from materials import material
from stage04 import FOOT, ORBIT
from projection import HEIGHT


def framework(sc):
    # 本撮影用と同じ Erection で、支点から3段の面までを実際のキーで動かす。
    # 外板、塔、海はここでは組まない。支持腕の根元だけはキーの受け側として用意。
    def mount(name):
        obj = bpy.data.objects.new(name,None)
        sc.collection.objects.link(obj)
        return obj
    for z in (88.,63.,36.):
        mount(f'Swing arm {z}')
    root = mount('Base')
    root.location = FOOT
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = ORBIT
    axis = mount('Axis')
    axis.parent = root
    return Erection(SimpleNamespace(sc=sc,root=root,hero=axis,collections=[],
                                    stages=[],surface=[]))


def clearance(shot, expected):
    sc = shot.sc
    rows = []
    for f in range(START,STOP+1):
        k = f+87
        for delta in (-.25,0.,.25):
            at = k+delta
            sc.frame_set(int(at),subframe=at-int(at))
            dg = shot.office.depsgraph
            matrix = np.array(shot.build.hero.evaluated_get(dg).matrix_world)
            axis = matrix[:3,2]/np.linalg.norm(matrix[:3,2])
            if delta==0.:
                assert np.linalg.norm(axis-expected[f]['axis'])<1.e-6
                assert np.linalg.norm(matrix[:3,3]-expected[f]['origin'])<1.e-5
            gaps = []
            for shell,lock in zip(shot.build.frames,CLOSURES,strict=True):
                if k>=lock+28:
                    continue
                ev = shell.evaluated_get(dg)
                mesh = ev.to_mesh()
                try:
                    vertices = np.empty((len(mesh.vertices),3),'f')
                    mesh.vertices.foreach_get('co',vertices.ravel())
                    plane = np.array(ev.matrix_world)[2]
                    z = vertices@plane[:3]+(plane[3]-FOOT.z)
                    gaps.append(float(z.min()*1000.))
                finally:
                    ev.to_mesh_clear()
            top = matrix[:3,3]+HEIGHT*matrix[:3,2]
            rows.append(dict(F=f+delta,axis=axis.tolist(),tip=top.tolist(),clearance_mm=gaps))
    write(OUT/'wire_clearance.json',rows)
    floor = min(min(r['clearance_mm']) for r in rows)
    print('VERIFIED 支点と線材',len(rows),floor,flush=True)
    assert floor>=0.


def bench(shot, early=False):
    sc = shot.sc
    sheet = bpy.data.objects.new('WS_Blueprint_Sheet',bpy.data.meshes.new('Paper'))
    sc.collection.objects.link(sheet)
    m,s,end = material('Paper')
    p = s.node('BsdfPrincipled')
    s.set(p,Base_Color=s.mix(.5,(.65,.5,.2),(.15,.1,.05)))
    s.out(end,'Surface',p.outputs[0])
    sheet.data.materials.append(m)
    shot.build = framework(sc)
    for f in range(START,STOP+1):
        inserted(shot,load(ref(f)/f'frames/{f:04}.json')['camera'])
    if early:
        from reveal8 import Foreshortened, RISE, FIRST_RIB, LAST_RIB
        model = Foreshortened(shot,RISE)
        sequence = [473,459,428,*range(FIRST_RIB,LAST_RIB+1)]
    else:
        model = Lift(shot,BOUNCE)
        sequence = [473,539,424,*range(START,STOP+1)]
    lens = Aperture(shot)
    results = {}
    for f in sequence:
        k = f+87
        prior = load(ref(f)/f'frames/{f:04}.json')
        lens.mute(False)
        lamp = shot.study.lamps['Print'][0]
        lamp.data.energy = prior['lights']['Print']
        simulated = frame(sc,k)
        assert simulated['lens_mm']==prior['camera']['lens_mm']
        detail = model.update(shot,k,prior)
        prior['camera'] = simulated
        lens.set(k,prior,detail)
        if f in results:
            assert results[f]==detail
        results[f] = detail
        assert abs(detail['planes']['section']['x']-640.) < 115.
        assert max(q['coc_px'] for q in detail['planes'].values())<2.1
        assert all(link.is_valid for t in (m,*[o.data.materials[0] for o in shot.build.frames])
                   for link in t.node_tree.links)
    if early:
        comparison = load(OUT/'hoops.json')
        for f in (FIRST_RIB,LAST_RIB):
            assert results[f]['chalk']==0.
            assert results[f]==dict(comparison[str(f)],take=RISE,chalk=0.)
        write(OUT/'reveal.json',results)
    else:
        clearance(shot,results)
        write(OUT/'hoops.json',results)


if __name__=='__main__':
    bench(small_room(bpy.context.scene),early='reveal' in sys.argv)
    print('VERIFIED 線材と紙',flush=True)
