"""Scene 2 本番終端の評価後行列、各アクションの位相と解析接線。次の場面は描画しない。"""
from pathlib import Path
import sys,json,math,hashlib,fcntl,bpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from shoot import *
from load_check import surface,STAGE_ROTATION,ORIGIN
from camera_trace import matrix
import numpy as np,grip,stride,run_cycle
from mathutils import Vector


def tangent():
    # 追走の基底は速度一定。F756は PCHIP の節点で、手持ち成分の終了後。
    rail=PathCurve(CHASE)
    j=int(np.where(rail.x==END)[0][0])
    dx,dy,dz,daz,delv,dl,df,da=rail.m[j]*30
    x,y,z,az,el,lens,focus,aperture=rail.y[j]
    center=np.array(chase(END))+x*np.array(R)+y*np.array(D)
    horizontal=np.array(R)*dx+np.array(D)*(dy+PACE[1])
    heading=np.array(Quaternion(U,-math.radians(az))@D)
    omega=math.radians(delv)*np.cross(heading,[0,0,1])-math.radians(daz)*np.array(U)
    h,k,_=(center-np.array(ORIGIN))@np.array(STAGE_ROTATION)
    dh,dk,_=horizontal@np.array(STAGE_ROTATION)
    radius=math.hypot(h,k*.78)
    assert 13<radius<43 and k<57
    # v4/s02_terrain.height 内の flats と swales のみ有効な範囲での全微分。
    dr=(h*dh+k*dk*.78**2)/radius
    a=h*.064+k*.054+.75*math.sin(k*.018)
    b=k*.088-h*.048
    t=(radius-13)/44
    hills=.98*math.sin(a)+.76*math.cos(b)
    vh=.98*math.cos(a)*(dh*.064+dk*(.054+.75*.018*math.cos(k*.018)))-.76*math.sin(b)*(.088*dk-.048*dh)
    dfloor=.038*math.cos(h*.33+k*.21)*(.33*dh+.21*dk)-.031*math.sin(k*.48-h*.19)*(.48*dk-.19*dh)
    dfloor+=vh*t*t*(3-2*t)+hills*6*t*(1-t)*dr/44
    v=horizontal+np.array([0,0,dz+dfloor])
    fov_rate=lambda s:-s*dl/(lens*lens+s*s*.25)
    return dict(velocity_world_m_s=v.tolist(),angular_velocity_world_rad_s=omega.tolist(),lens_mm_s=dl,
         fov_x_rad_s=fov_rate(36),fov_y_rad_s=fov_rate(20.25),focus_m_s=df,fstop_s=da,exposure_ev_s=0.,
         rail=CHASE.tolist(),derivatives_per_frame=rail.m.tolist(),ground_rate_m_s=dfloor,ground_radius=radius,
         right=list(R),forward=list(D),target_speed=PACE[1],stage_rotation=matrix(STAGE_ROTATION),stage_origin=list(ORIGIN))


def hash_arrays(*parts):
    h=hashlib.sha256()
    for part in parts:h.update(np.asarray(part,dtype='<f4').tobytes())
    return h.hexdigest()


def asset_sources():
    files={}
    for ds in (bpy.data.volumes,bpy.data.images):
        for obj in ds:
            if not obj.filepath:continue
            p=Path(bpy.path.abspath(obj.filepath)).resolve()
            packed=getattr(obj,'packed_file',None)
            if packed:
                info=dict(packed=True,sha256=hashlib.sha256(packed.data).hexdigest())
            elif p.is_file():
                info=dict(packed=False,path=str(p.relative_to(HOME)) if p.is_relative_to(HOME) else str(p),sha256=digest(p))
            else:info=dict(missing=True,users=obj.users,path=str(p))
            files[obj.name]=info
    return files


def handoff(sc,folder):
    metal(sc)
    settings=json.loads((folder/'settings.json').read_text())
    assert digest(Path(bpy.data.filepath))==settings['source']
    poses={r['frame']:r for r in json.loads((folder/'camera.json').read_text())['rows']if r['frame']>=740}
    meta=json.loads((folder/'frames/0756.json').read_text())
    sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1280,720,100
    sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1
    sc.render.fps,sc.render.fps_base=30,1
    sc.render.use_motion_blur=True
    sc.render.motion_blur_position='CENTER'
    sc.render.motion_blur_shutter=.5
    sc.view_settings.view_transform='AgX'
    make(sc)
    rims(sc)
    relight.configure(sc,'chosen')
    field=fields.Fields(sc)
    grain=look.optics(sc)
    sc.frame_set(END)
    field.update(sc,END)
    grain(1116)
    assert field.block==7 and len(field.layers)==len(meta['layer_counts'])
    layers=[]
    for i,(o,base,pts,attrs)in enumerate(field.layers):
        mesh=o.data
        assert len(mesh.vertices)==meta['layer_counts'][i]
        verts=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',verts.ravel())
        attributes={}
        for name,(key,typ,values) in attrs.items():
            if not len(verts):continue
            a=np.empty((len(verts),values.shape[1]),'f')
            mesh.attributes[name].data.foreach_get(key,a.ravel())
            attributes[name]=hash_arrays(a)
        layers.append(dict(name=o.name,matrix_world=matrix(o.matrix_world),count=len(verts),points=hash_arrays(verts),
             attributes=attributes,seed=230+fields.xhash(o.name)))
    assets=asset_sources()
    group=sc.objects['Armature']
    people=list(grip.actors(sc))
    rigged={'animal':group,**{n:a[0]for n,a in zip('ABC',people)}}
    animal=json.loads((OUT/'motion01/target.json').read_text())
    dust=json.loads((OUT/'motion01/dust.json').read_text())
    streaks=[o for o in sc.objects if o.name.startswith('Footstep ') and 733<=float(o.name.split()[2])<=764]
    response=sc.objects[FUR].data.shape_keys
    fur_keys=['Chest lag','Pelvis lag']+['Inertial response '+str(i)for i in range(4)]
    graph=bpy.context.evaluated_depsgraph_get()
    lights=relight.state(sc)
    assert lights==meta['lighting']
    seq=[]
    controls={}
    for name,(arm,staff,skin,wood) in zip('ABC',people):
        i='ABC'.index(name)
        controls[name]=dict(stride_frames=STRIDES[i],support_target=TARGET[i],lag_m=LAG[i],side_m=SIDES[i],
            speed_m_s=PACE[i],first_right=int(arm['first_right']),contacts=list(arm['plant_contacts']),
            staff=staff.name,hold=staff['holds'].to_dict(),extent=list(staff['extent']))
    arm,staff,skin,wood=people[1]
    expected=json.loads((OUT/'still06/ballistic.json').read_text())['ground_f']
    def lowest(f):
        sc.frame_set(int(f),subframe=f%1)
        obj=wood.evaluated_get(graph)
        v=np.empty((len(obj.data.vertices),3),'f')
        obj.data.vertices.foreach_get('co',v.ravel())
        m=np.asarray(obj.matrix_world)
        xyz=v@m[:3,:3].T+m[:3,3]
        floor=surface(xyz)
        j=int(np.argmin(floor))
        return dict(f=f,minimum_m=float(floor[j]),vertex=j,xyz=xyz[j].tolist(),count=len(v))
    contact=[lowest(f)for f in (756,756.25,758.75,expected,758.875)]
    lo,hi=758.75,758.875
    assert contact[2]['minimum_m']>0 and contact[-1]['minimum_m']<0
    for _ in range(15):
        mid=(lo+hi)*.5
        if lowest(mid)['minimum_m']>0:lo=mid
        else:hi=mid
    print('CONTACT',expected,lo,hi,contact[3],flush=True)
    for f in [755.,755.75,755.875,756.,756.125,756.25,757.,758.75,758.875,759.]:
        actual=camera_trace.sample(sc,f,END,360)
        for key in ['camera_world','projection','lens_mm','fstop','focus_m','shutter_position','shutter_frames','exposure_ev']:
            assert actual[key]==poses[f][key],(f,key)
        data=dict(f=f,rigs={},staff={},grit={},grass_time={},lamps=relight.state(sc),
             fur={n:response.key_blocks[n].value for n in fur_keys},elephant_source_k=phase(f),
             support=animal[round((f-FIRST)*8)]['limbs'])
        for name,armature in rigged.items():
            rig=armature.evaluated_get(graph)
            bones={b.name:matrix(rig.matrix_world@b.matrix)for b in rig.pose.bones}
            data['rigs'][name]=dict(matrix_world=matrix(rig.matrix_world),bones=bones)
            source=poses[f][name]
            if name=='animal':
                targets={k:v['p']for k,v in source.items()}
            else:
                targets={k:v for k,v in source['points'].items() if k in bones}
                data['rigs'][name]['phase_rad']=run_cycle.rhythm(armature,f)
            for k,p in targets.items():assert np.linalg.norm(np.array(bones[k])[:3,3]-p)<1.e-4,(name,f,k)
        for n,(_,s,_,w) in zip('ABC',people):
            m=s.matrix_world
            for q,x in zip(['butt','tip'],s['extent']):
                assert np.linalg.norm(np.array(m@Vector((x,0,0)))-poses[f][n]['points'][q])<1.e-4,(f,n,q)
            data['staff'][n]=dict(matrix_world=matrix(m),wood=matrix(w.matrix_world),held=n!='B')
        for o in streaks:
            if o.hide_render:continue
            data['grit'][o.name]=dict(matrix_world=matrix(o.matrix_world),alpha=o.color[3])
        for g in bpy.data.node_groups:
            if 'field layer' not in g.name:continue
            data['grass_time'][g.name]={n.name:n.outputs[0].default_value for n in g.nodes if n.type=='VALUE' and n.outputs[0].is_linked}
        seq.append(data)
        print('STATE',f,len(data['grit']),len(data['grass_time']),flush=True)
    out=dict(analytical=tangent(),assets=assets,layers=layers,field_limit=sc.get('continue_to'),controls=controls,
             field_block=field.block,dust_launch=[s for s in dust if s[1]>=733],samples=seq,probe=contact,
             first_crossing_bracket=[lo,hi],source=digest(Path(bpy.data.filepath)))
    save(folder/'qa/continuity.json',out)


if __name__=='__main__':
    with (OUT.parent/'render.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        handoff(bpy.context.scene,OUT/'final01')
