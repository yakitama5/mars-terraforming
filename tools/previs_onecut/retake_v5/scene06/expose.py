"""元の実写照合済み衣装・旗・接触を、v5用の堆積層、再計算した飛砂とアークで撮影。"""
from pathlib import Path
import os
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ground
ground.use()
from base06 import read, dump, sha, start, HOME
import bpy
import numpy as np
import orbit, camera06, shoot06, surface06, movement06, soil, touch06, rig06, camera_trace
from stunt06 import planted
from base06 import S

assert os.environ.get('MARS_SERIAL_LOCK')==str(ground.OUT.parent/'cycles.lock')
for mod in (shoot06,surface06,movement06,touch06,rig06):
    mod.DIR=ground.DIR
shoot06.DST=surface06.DST=ground.DST
surface06.powder=soil.powder
camera06.track=orbit.track
bake=camera06.bake
instance=surface06.Mare


class Mare(instance):
    def __init__(self,sc,z):
        super().__init__(sc,z)
        for ob in self.rocks:
            if np.hypot(*ob.location[:2])<1.88+max(ob.scale):
                ob.hide_render=ob.hide_viewport=True
        global flag
        flag=self.flag


def camera(sc,folder):
    cam=bake(sc,folder)
    assert read(folder/'handles.json')['post']==read(HOME/'final01/handles.json')['post']
    assert read(folder/'track.json')==read(HOME/'final01/track.json')
    if not (folder/'fixed.json').is_file():
        movement06.fixed_check(sc,folder)
        graph=bpy.context.evaluated_depsgraph_get()
        sc.frame_set(94)
        shape=flag.evaluated_get(graph)
        points=movement06.eva.raw(shape.data)
        hit=touch06.collision(points,movement06.topology(shape.data))
        assert hit['first_frame']==94 and hit['first_contact']<camera06.hold
        dump(folder/'contact.json',hit)
        data=orbit.measure()
        exact=[camera_trace.sample(sc,t/8,0,2315) for t in range(94*8,360*8+1)]
        world=np.array([item['position_m'] for item in exact])/S
        radius=world[:,:2]-orbit.PIVOT
        azimuth=np.degrees(np.unwrap(np.arctan2(radius[:,0],-radius[:,1])))
        speed=np.linalg.norm(np.diff(world,axis=0),axis=1)*240
        data['actual']=dict(samples=len(exact),sweep_deg=azimuth[(169-94)*8]-azimuth[(292-94)*8],
           min_speed_m_s=speed[(121-94)*8:].min(),material=sha(ground.DIR/'floor.npz'),
           status='evaluated camera / local metres',rows=np.c_[np.arange(len(exact))/8+94,world,azimuth].tolist())
        dump(folder/'orbit.json',data)
        print('VERIFIED first contact',hit['first_contact'],'arc',data['actual']['sweep_deg'],flush=True)
    return cam


camera06.bake=camera
surface06.Mare=Mare
if __name__=='__main__':
    folder,args=start()
    shoot06.run(folder,*args)
