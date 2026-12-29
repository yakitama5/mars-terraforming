from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
"""評価した実カメラ、窓と反射、着座、周回と投影を同じ時間軸で測る。"""
from stage07 import *
from navigate07 import inspect,continuous
import orbital_checks as oc,orbital_motion as om,thrusters,eva
from mathutils.bvhtree import BVHTree
from math import tan,asin
def sample(shot,folder):
    sc=shot.sc;cam=sc.camera;ship=shot.ship
    shot.settle(121,True)
    dg=bpy.context.evaluated_depsgraph_get()
    rigid,pane,hull=oc.fixed(shot,dg)
    print('VERIFIED rigid',str(rigid)[:230],flush=True)
    seal(folder/'rigid.json',rigid)
    inner=shot.stage.glass;outer=shot.stage.shell
    globe,seal0=(BVHTree.FromObject(o,dg)for o in [inner,outer])
    ctr=V(eva.raw(inner.data).mean(0))
    poses=[];rows=[];rays=[];seat=[];frames=np.arange(-130,4497)/8
    previous=None
    for f in frames:
        s=camera_trace.sample(sc,float(f),0,F0)
        poses.append(s)
        dg=bpy.context.evaluated_depsgraph_get()
        matrix=M(s['camera_world'])
        head=shot.head.evaluated_get(dg).matrix_world.copy()
        lens=s['lens_mm'];focus=s['focus_m']/S
        rel=(head.inverted()@matrix).normalized()
        local=oc.metric(ship.root.evaluated_get(dg))
        view=(local@matrix).normalized()
        helmet=(local@head).normalized()
        front=helmet@GOLD
        axis=helmet.to_quaternion()@X
        pilot=ship.pilot.evaluated_get(dg)
        neck=pilot.pose.bones['mixamorig:Neck']
        socket=local@pilot.matrix_world@neck.head
        frame=ship.root.evaluated_get(dg).matrix_world
        assert (frame.translation-shot.route.ship(f+40)*S).length<.001 or f<69
        shell=max(float(abs(np.array(head.inverted()@o.matrix_world)-np.eye(4)).max())for o in [inner,outer])
        row=dict(frame=f,focus=focus,axis=list(axis),up=(helmet.to_quaternion()@Z).z,attitude=list(head.to_quaternion()),
            actuator_mm=(helmet.translation-helmet.to_quaternion()@STEM-socket).length*1000.,relative_eye=list(view.translation),
            pupil=list(rel.translation),shells=shell,front_cos=axis.dot((view.translation-helmet.translation).normalized()),
            normal=helmet.to_3x3().determinant(),lens=lens,exposure=s['exposure_ev'],clock=clock(f),
            progress=progress(40+f),ship=list(frame.translation),range=view.translation.length,head=list(head.translation))
        if previous is not None:
            rv=(previous.inverted()@head.to_quaternion());row['head_deg_s']=degrees(2*atan2(V((rv.x,rv.y,rv.z)).length,abs(rv.w)))*240
        previous=head.to_quaternion()
        if f<=208:
            ray=oc.aim_at(rel,lens,.5,.5)
            loc,normal,face,d=globe.ray_cast(rel.translation,ray)
            if d is not None:
                row.update(center_hit_m=d,focus_offset_mm=(focus-d)*1000.,incidence=-normal.dot(ray),side_of_seal=seal0.ray_cast(rel.translation,ray,d)[0]is None)
            row.update(visor_xy=projection(view,front,lens),center=projection(rel,ctr,lens),
                gold_m=(view.translation-front).length,sight_m=(rel.translation-ctr).length)
            if 45<=f<=155:
                line=[]
                for x in range(101):
                    r=oc.aim_at(rel,lens,x*.01,.5)
                    distance=globe.ray_cast(rel.translation,r)[3]
                    if distance is not None and seal0.ray_cast(rel.translation,r,distance)[0]is None:line.append(x*.01)
                row['visor_span']=line[-1]-line[0]if line else 0.
        if 69<=f<=203:
            near=sc.camera.data.clip_start/S
            clip=[view@V((sx*18*near/lens,sy*10.125*near/lens,-near))for sx in(-1,1)for sy in(-1,1)]
            row['hull_m']=min(hull.find_nearest(p)[3]for p in [*clip,view.translation])
            row['silica_m']=min(pane.find_nearest(p)[3]for p in [*clip,view.translation])
            v=front-view.translation
            row['through_window']=pane.ray_cast(view.translation,v.normalized(),v.length)[0]is not None
            row['obstruction']=hull.ray_cast(view.translation,v.normalized(),v.length)[0]is not None
            row['role']=axis.y
        if f in [93,108,121,135,140,152]:
            rec=oc.reflected(shot,rel,dg,float(f),lens,globe,seal0)
            rays.append(rec)
            print('STEP reflection',f,rec['tested'],rec['rails'],len(rec['panel']),flush=True)
        if f>=258:
            mars=local@shot.mars.bodies[0].evaluated_get(dg).matrix_world.translation;dist=(mars-view.translation).length
            if f==258:print("MARS",dist,shot.mars.bodies[0].evaluated_get(dg).matrix_world,flush=True)
            assert 68000<dist<72000,dist
            row.update(disk=2*lens*tan(asin(RADIUS/dist))/20.25,planet_xy=projection(view,mars,lens),
                depth_reserve_m=cam.data.clip_end/S-(dist+1.014*RADIUS),ship_xy=projection(view,V(),lens),
                bells=[projection(view,V(v),lens)for v in ship.engines.axes],nose=projection(view,Y*17.9,lens),tail=projection(view,-Y*18,lens))
            row["depth_m"]=-(view.inverted()@mars).z
            if row["depth_m"]>RADIUS*1.014:
                row["disk_bounds"]=om.bounds(row);row["atmosphere_bounds"]=om.bounds(row,True)
        rows.append(row)
        if not f%50:print('STEP optical',f,flush=True)
    measures=camera_trace.measure(poses,0)
    dump(folder/'trace.json',measures)
    kin=inspect(frames,np.array([s['position_m']for s in poses]),continuous([s['rotation_quaternion_wxyz']for s in poses]),continuous([r['attitude']for r in rows]),None)
    dump(folder/'optical.json',dict(rows=rows,rays=rays,measured=kin,rigid=rigid,shell=shot.stage.rays,code=code()))
    print('VERIFIED actual',kin[1],flush=True)
if __name__=='__main__':
    folder,args=start()
    shot=Stage(folder,False)
    sample(shot,folder)

