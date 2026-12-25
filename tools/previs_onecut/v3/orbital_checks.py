"""月面の位置、窓の光路、操縦姿勢、翼、合焦範囲と火星を評価済みの3D形状から測定。"""
import json
from math import atan2,degrees,tan,asin,sqrt
import bpy
import numpy as np
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree
import eva
from lunar_checks import tree,tri,window,range_of
from moon_path import SCALE
from orbital_path import COUNT,GOLD,X,Y,Z,RADIUS,STEM,TITLE
from orbital_ship import PLANE
from last_light import START,SPAN


def samples():
    return sorted(set(range(COUNT+1)) | {i/4 for i in range(336,933)}
                  | {i/8 for i in range(966,1229)} | {599.75,600.25,601.})


def incoming(shot,prior):
    shot.sc.frame_set(shot.offset)
    got=shot.moon.state()
    result=dict(geometry=got['soil_sha256']==prior['soil_sha256'],
                sky=got['env']==prior['env'],rays=got['helmet'])
    for k in ('bodies','bones'):
        if got[k].keys()!=prior[k].keys():
            raise ValueError(('月面の物体の引継ぎ漏れ',k))
        d={name:float(np.abs(np.subtract(a,prior[k][name])).max()) for name,a in got[k].items()}
        result[k]=dict(total=len(d),worst=max(d,key=d.get),error=max(d.values()))
    return result


def geometry(objects,dg,inv):
    parts=[]
    faces=[]
    off=0
    for obj in objects:
        o=obj.evaluated_get(dg)
        xyz=eva.located(o.data,inv@o.matrix_world)
        parts.append(xyz)
        faces.append(tri(o.data)+off)
        off+=len(xyz)
    return np.vstack(parts),np.vstack(faces)


def mesh(cargo,name):
    r=cargo[name]
    return [o for o in [r,*r.children_recursive] if o.type=='MESH']


def metric(root):
    return M.Scale(root.scale.x,4)@root.matrix_world.inverted()


def fixed(shot,dg):
    ship=shot.ship
    parts=ship.items
    inv=metric(ship.root)
    def item(name):
        return tree(*geometry(mesh(parts,name),dg,inv))
    pilot=ship.cabin[0]
    xyz,faces=geometry([pilot],dg,inv)
    body=tree(xyz,faces)
    gloves={}
    for j,side in enumerate(('Left','Right')):
        hand=side+'Hand'
        indices=[v.index for v in pilot.data.vertices if any(
            hand in pilot.vertex_groups[g.group].name and g.weight>.15 for g in v.groups)]
        support=item('Arm support '+str(j))
        dist=np.array([support.find_nearest(p)[3] for p in xyz[indices]])*1000.
        gloves[side]=dict(vertices=len(indices),gap_mm=float(dist.min()),
                         overlap=len(support.overlap(body)))
    mount={}
    shafts={'fwd':item('hab_B'),'aft':item('AUR_silver_MLI')}
    for k in ('fwd_R','fwd_L','aft_R','aft_L'):
        bracket=item('Root mount '+k)
        base=shafts[k[:3]]
        wing=item('wing_'+k)
        mount[k]=[len(bracket.overlap(t)) for t in (base,wing)]
    seat=item('cabin_seat')
    controls=item('AUR_console_screen')
    pad=item('Flight director | gimbal')
    hull=item('cockpit_hull')
    pane=item(PLANE)
    radar,*_=geometry([parts['AUR_console_screen']],dg,inv)
    result=dict(gloves=gloves,body_vertices=len(xyz),mount=mount,bores=ship.engines.tolerance,
                screen_gap_mm=range_of([pad.find_nearest(p)[3]*1000. for p in radar]),
                penetration={key:len(ob.overlap(body)) for key,ob in [
                    ('seat',seat),('cabin',hull),('console',item('cabin_console')),('hinge',pad),
                    ('panel',controls),('glass',pane),('floor',item('Cabin floor'))]})
    return result,pane,hull


def aim_at(m,lens,x,y):
    return (m.to_quaternion()@V(((x-.5)*36.,(.5-y)*20.25,-lens))).normalized()


def projection(matrix,xyz,lens):
    p=matrix.inverted()@xyz
    return [.5-p.x*lens/(p.z*36.),.5+p.y*lens/(p.z*20.25)]


def reflected(shot,h,dg,n,lens,globe,seal):
    # 用途ごとにガラス面、殻、室内装置を交差判定。ガラス越しの直進成分を使用。
    parts=shot.ship.items
    names=[]
    arrays=[]
    faces=[]
    off=0
    inv=shot.head.matrix_world.inverted()
    for name,o in parts.items():
        if o.type!='MESH' or name in ('Mars','Mars_atmosphere','title') or name.startswith('AUR_glass_'):
            continue
        if o not in shot.ship.solids:
            continue
        if shot.ship.extremes[shot.ship.solids.index(o)]<11.:
            continue
        xyz,f=geometry([o],dg,inv)
        arrays.append(xyz)
        faces.append(f+off)
        names.extend([name]*len(f))
        off+=len(xyz)
    cabin=tree(np.vstack(arrays),np.vstack(faces))
    samples=0
    hits=[]
    bars=0
    for j in range(5,97,2):
        for i in range(19,82):
            d=aim_at(h,lens,i/100.,j/100.)
            contact,normal,_,s=globe.ray_cast(h.translation,d)
            if contact is None or seal.ray_cast(h.translation,d,s)[0] is not None:
                continue
            samples+=1
            bounce=d.reflect(normal)
            _,_,i_face,_=cabin.ray_cast(contact+.001*bounce,bounce,3.)
            if i_face is None:
                continue
            name=names[i_face]
            if name=='AUR_console_screen':
                hits.append((i/100.,j/100.))
            if name.startswith(('Display rail','Deck lighting')):
                bars+=1
    return dict(frame=n,tested=samples,rails=bars,panel=hits)


def trace(shot,state):
    sc=shot.sc
    layer=bpy.context.window.view_layer
    ground,cabin=shot.layers
    bpy.context.window.view_layer=ground
    entry=incoming(shot,state['moon'])
    bpy.context.window.view_layer=cabin
    sc.frame_set(shot.offset+161)
    dg=bpy.context.evaluated_depsgraph_get()
    rigid,pane,hull=fixed(shot,dg)
    inner=sc.objects[eva.GLASS]
    outer=sc.objects[eva.SHELL]
    globe,seal=(BVHTree.FromObject(o,dg) for o in (inner,outer))
    rays=[]
    rows=[]
    prev=prev_n=None
    for n in samples():
        sc.frame_set(shot.offset+int(n),subframe=n%1.)
        camera=sc.camera.matrix_world.copy()
        lens=sc.camera.data.lens
        focus=sc.camera.data.dof.focus_distance/SCALE
        h=shot.head.matrix_world.copy()
        relative=(h.inverted()@camera).normalized()
        local=metric(shot.ship.root)
        view=(local@camera).normalized()
        helmet=(local@h).normalized()
        front=helmet@GOLD
        z=helmet.to_quaternion()@Z
        axis=helmet.to_quaternion()@X
        grip=shot.ship.pilot.pose.bones['mixamorig:Neck']
        socket=local@shot.ship.pilot.matrix_world@grip.head
        center=(h.inverted()@inner.matrix_world)
        outer_m=h.inverted()@outer.matrix_world
        row=dict(frame=n,focus=focus,axis=list(axis),up=z.z,
                 actuator_mm=(helmet.translation-helmet.to_quaternion()@STEM-socket).length*1000.,
                 relative_eye=list(view.translation),pupil=list(relative.translation),
                 shells=max(float(np.abs(np.array(mat)-np.eye(4)).max()) for mat in (center,outer_m)),
                 front_cos=axis.dot((view.translation-helmet.translation).normalized()),
                 normal=helmet.to_3x3().determinant(),lens=lens,exposure=sc.view_settings.exposure)
        if prev is not None:
            step=(prev.inverted()@h.to_quaternion())
            rate=2.*degrees(atan2(V((step.x,step.y,step.z)).length,abs(step.w)))*30./(n-prev_n)
            row.update(head_deg_s=rate)
        prev,prev_n=h.to_quaternion(),n
        if n<=201:
            ray=aim_at(relative,lens,.5,.5)
            _,_,_,d=globe.ray_cast(relative.translation,ray)
            if d is not None:
                row.update(center_hit_m=d,focus_offset_mm=(focus-d)*1000.)
            row['visor_xy']=projection(view,front,lens)
            if 85<=n<=190:
                line=[]
                for x in range(101):
                    r=aim_at(relative,lens,x*.01,.5)
                    dist=globe.ray_cast(relative.translation,r)[3]
                    if dist is not None and seal.ray_cast(relative.translation,r,dist)[0] is None:
                        line.append(x*.01)
                row['visor_span']=line[-1]-line[0] if line else 0.
        if START<=n<=243:
            near=sc.camera.data.clip_start/SCALE
            clip=[view@V((sx*18.*near/lens,sy*10.125*near/lens,-near))
                  for sx in (-1,1) for sy in (-1,1)]
            row['hull_m']=min(hull.find_nearest(p)[3] for p in [*clip,view.translation])
            row['silica_m']=min(pane.find_nearest(p)[3] for p in [*clip,view.translation])
            v=front-view.translation
            row['through_window']=pane.ray_cast(view.translation,v.normalized(),v.length)[0] is not None
            row['obstruction']=hull.ray_cast(view.translation,v.normalized(),v.length)[0] is not None
            row['role']=axis.y
        if n in (133,148,161,175,180,192):
            rays.append(reflected(shot,relative,dg,n,lens,globe,seal))
        if n>=298:
            mars=local@shot.mars.bodies[0].matrix_world.translation
            dist=(mars-view.translation).length
            disk=2.*lens*tan(asin(RADIUS/dist))/20.25
            row['disk']=disk
            row['planet_xy']=projection(view,mars,lens)
            row['depth_reserve_m']=sc.camera.data.clip_end/SCALE-(dist+1.014*RADIUS)
            row['ship_xy']=projection(view,V(),lens)
            row['bells']=[projection(view,V(v),lens) for v in shot.ship.engines.axes]
            row['nose']=projection(view,Y*17.9,lens)
            row['tail']=projection(view,-Y*18.,lens)
        rows.append(row)
    bpy.context.window.view_layer=layer
    report=dict(entry=entry,samples=len(rows),rigid=rigid,reflections=rays,rows=rows)
    (shot.folder/'optical_path.json').write_text(json.dumps(report,ensure_ascii=False,allow_nan=False))
    return report
