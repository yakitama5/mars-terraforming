"""投げ手と槍の露光。シャッター開放、中央、閉鎖時に頂点とカメラを再評価する。"""
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure as rig

ROOT = rig.ROOT
SAVE = ROOT/'shutter'
W,H = rig.W, rig.H


def pose(sc,timecode,members,faces):
    sc.frame_set(int(timecode),subframe=timecode-int(timecode))
    graph = bpy.context.evaluated_depsgraph_get()
    cam = sc.camera
    world = np.asarray(cam.matrix_world)
    view = np.linalg.inv(world)
    lens = W*cam.data.lens/cam.data.sensor_width
    records = {}
    for tag,obj in members:
        instance = obj.evaluated_get(graph)
        assert not instance.hide_render
        key = instance.name
        matrix = view@np.asarray(instance.matrix_world)
        points = rig.vertices(instance.data)
        if key not in faces:
            faces[key] = rig.triangles(instance.data)
        assert len(faces[key])==len(instance.data.loop_triangles)
        screen = points@matrix[:3,:3].astype('f').T + matrix[:3,3].astype('f')
        records[key] = (tag, np.ascontiguousarray(screen))
    return records,lens,world


def extent(points,f):
    d = -points[:,2]
    visible = (d>.08)&(np.abs(points[:,0])*f<810.*d)&(np.abs(points[:,1])*f<490.*d)
    image = points[:,:2]*(f/np.maximum(.08,d))[:,None]
    return image,visible


def length(records):
    # 見えている手と投槍の速度が、全身の速度より大きければサンプルを増やす。
    travel = []
    for name in records[1][0]:
        points = [extent(row[name][1],lens) for row,lens,_ in records]
        valid = np.logical_or.reduce([v for uv,v in points])
        if valid.any():
            xy = [uv[valid] for uv,v in points]
            delta = np.linalg.norm(xy[1]-xy[0],axis=1)+np.linalg.norm(xy[2]-xy[1],axis=1)
            travel.append(float(np.max(delta)))
    return max([0.,*travel])


def render(sc,members,faces,draw,row):
    g,t = row['G'],row['stage']
    clock = row['camera']
    assert clock['shutter_position']=='CENTER' and clock['shutter_frames']==.5
    records = [pose(sc,t+dt,members,faces) for dt in (-.25,0.,.25)]
    assert np.max(np.abs(records[1][2]-clock['camera_world']))<.0002
    distance = length(records)
    count = int(min(65,max(7,1+2*np.ceil(distance/4.15))))
    proof = json.loads((ROOT/f'projection/{g:04}.json').read_text())
    assert proof['camera']==row['reference']
    light = np.array(proof['lamps']['Actors • sunlight along the coat and shoulder'])
    canvas = np.zeros((H,W,4,2),'f')
    z = np.zeros((H,W),'f')
    ids = np.zeros((H,W),'u1')
    key = np.zeros_like(ids)
    # 頂点は右手系のカメラ座標。投影時にだけZの向きを反転する。
    view = np.eye(4)[:3]
    view[2] *= -1.
    with np.load(ROOT/f'projection/{g:04}.npz',allow_pickle=False) as arch:
        front = arch['depth'].astype('f')
        tags = arch['tag']
    floor = np.zeros_like(front)
    np.divide(1.,front+.015,out=floor,where=(tags>0)&(tags<7)&(front>0))
    for i in range(count):
        tick = (i+.5)*2./count
        index = int(tick)
        mix = float(tick-index)
        start,f1,m1 = records[index]
        end,f2,m2 = records[index+1]
        f = f1*(1.-mix)+f2*mix
        direction = ((1.-mix)*m1[:3,:3]+mix*m2[:3,:3]).T@light
        matrix = np.r_[view.ravel(),f,clock['clip_m'],direction].astype('f')
        np.copyto(z,floor)
        ids.fill(0)
        key.fill(0)
        for name,(tag,v0) in start.items():
            v1 = end[name][1]
            pts = v0 if mix==0. else v0*(1.-mix)+v1*mix
            tri = faces[name]
            draw(pts,len(pts),tri,len(tri),matrix,tag,W,H,z,ids,key)
        if i==count//2:
            # 半精度の遮蔽で接地面に生じる1画素未満の差だけを許容する。
            error = np.count_nonzero(np.where(tags>=7,tags,0)!=ids)
            assert error<max(75,.005*np.count_nonzero(tags>=7)), (g,error)
        y,x = np.nonzero(ids)
        target = ids[y,x]-7
        canvas[y,x,target,0] += 1.
        canvas[y,x,target,1] += key[y,x]/255.
    packed = np.rint(canvas*(255./count)).astype('u1')
    return packed,dict(G=g,count=count,peak=distance,center_error=int(error),camera=row['reference'])


def main():
    cfg = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    assert rig.sha(bpy.data.filepath)==cfg['source']
    assert all(rig.sha(HERE/k)==v for k,v in cfg['code'].items())
    rig.OUT = SAVE
    draw = rig.engine(cfg['library'])
    remaining = []
    for row in cfg['rows']:
        path = SAVE/f"{row['G']:04}.npz"
        note = path.with_suffix('.json')
        if note.exists():
            prior = json.loads(note.read_text())
            assert prior['camera']==row['reference'] and prior['recipe']==cfg['code']
            assert prior['sha']==rig.sha(path)
        else:
            remaining.append((path,row))
    if not remaining:
        return
    sc = rig.install('run')
    members = [(rig.category(o),o) for o in sc.objects if rig.category(o)>=7]
    assert len(members)==6
    faces = {}
    for path,row in remaining:
        start = time.monotonic()
        exposure,record = render(sc,members,faces,draw,row)
        np.savez_compressed(path,exposure=exposure)
        record.update(recipe=cfg['code'],seconds=time.monotonic()-start,sha=rig.sha(path))
        path.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n')
        print('露光',record['G'],record['count'],round(record['peak'],2),record['center_error'],
              round(record['seconds'],3),flush=True)


if __name__=='__main__':
    main()
