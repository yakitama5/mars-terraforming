"""シャツの裾を通して見える裏面の自己発光を、実際のメッシュと照合する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))

from visibility8 import (inspect_rig, head, pose, skin_bounce, soft_light, fingers,
                         ENTRY, EXIT, OUT, ref, load, write, np, raster, pixels, faces)
from relay8 import cloth_response
from lining8 import FAR, HIGH, light, selected


def survey(env):
    shot = env.shot
    head.install(shot)
    pose.apply(shot)
    skin_bounce.install(shot)
    soft_light.textile.amount = cloth_response
    soft_light.install(shot)
    light(env.body)
    folder = OUT/'lining'
    folder.mkdir(exist_ok=True)
    marks = {160:(1162,585),178:(1120,572),219:(1090,585)}
    stats = []
    for f in range(ENTRY,EXIT+1):
        env.at(f)
        body = env.body.evaluated_get(shot.office.depsgraph)
        m = np.array(body.matrix_world)
        assert np.linalg.det(m[:3,:3])>0.
        mesh = body.data
        xyz = fingers.read(mesh,'position')@m[:3,:3].T+m[:3,3]
        rest = fingers.read(mesh,'NB rest')
        camera = load(ref(f)/f'frames/{f:04}.json')['camera']
        tri = faces(mesh)
        z,hit,w = raster(pixels(camera,xyz),tri)
        with np.load(OUT/f'visibility/{f:04}.npz',allow_pickle=False) as a:
            valid = (a['label']==6)&(np.abs(a['mm']-z*1000)<2.)&(hit>=0)
        y,x = np.nonzero(valid)
        tr = tri[hit[y,x]]
        p,q,r = xyz[tr].transpose(1,0,2)
        normal = np.cross(q-p,r-p)
        away = np.einsum('ij,ij->i',normal,p-camera['position_m'])>0.
        a,b = x[away],y[away]
        points = np.einsum('ijk,ij->ik',rest[tr[away]],w[b,a])
        if f in marks:
            px,py = marks[f]
            assert (away&((x==px)&(y==py))).any(),(f,px,py)
        target = (points[:,1]>FAR)&(points[:,2]<HIGH)
        if target.any():
            bands = np.percentile(points[target],(0,50,100),axis=0).tolist()
        else:
            bands = []
        stats.append(dict(F=f,back=len(a),hem=int(target.sum()),rest=bands))
        np.savez_compressed(folder/f'{f:04}.npz',x=a.astype('i2'),y=b.astype('i2'),rest=points)
        if f%60==0 or f in marks:
            print('VERIFIED 裏地',f,len(a),int(target.sum()),flush=True)
    write(folder/'exposed.json',stats)
    print('VERIFIED 撮影範囲',len(selected()),flush=True)


if __name__=='__main__':
    inspect_rig.OUT = OUT
    inspect_rig.assemble(survey)
