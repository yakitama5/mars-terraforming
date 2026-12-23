"""変形後の左手、靴と実地面、旗の投影時刻、真空弾道、殻の向きを撮影前に検証する。"""
import json
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import eva
import moon_path
import pennant
from lunar_stage import mat
from mare import LM


def tri(me):
    a=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',a.ravel())
    return a


def tree(xyz,faces):
    return BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)


def subset(faces,mask):
    f=faces[mask[faces].any(1)]
    ix,loc=np.unique(f.ravel(),return_inverse=True)
    return ix,loc.reshape(-1,3)


def window(pts,view,lens):
    p=np.asarray(view)
    cam=(pts-p[:3,3])@p[:3,:3]
    xy=(cam[:,:2]*[1.,-16./9.])*(lens/36.)/np.maximum(.000001,-cam[:,2,None])+.5
    return xy


def range_of(values):
    return [float(min(values)),float(max(values))]


def projection(field,point,cam,lens):
    p=np.array(point)
    sun=np.array(moon_path.SUN)/-moon_path.SUN[2]
    dist=p[2]
    for _ in range(6):
        q=p+dist*sun
        dist=p[2]-field.sample(*q[:2])
    return dict(xyz=q.tolist(),xy=window(q[None,:],cam,lens)[0].tolist())


def module_feet(m):
    rows=[]
    for item in m.lander:
        if 'Strut' not in item.name and 'p2_03' not in str(item.parent.name):
            continue
        xyz=eva.raw(item.data)
        pad=(np.hypot(xyz[:,0]-.176,xyz[:,1]+.843)<.537)&(xyz[:,2]<.146)
        p=eva.located(item.data,m.root.matrix_world.inverted()@item.matrix_world)[pad]
        delta=p[:,2]-m.field.sample(*p[:,:2].T)
        dx,dy=xyz[pad,0]-.176,xyz[pad,1]+.843
        theta=(np.arctan2(dy,dx)*8./np.pi).astype(int)
        sectors=len(np.unique(theta[delta<=0.]))
        rows.append([item.name,len(p),int((delta<=0.).sum()),round(float(delta.min()*1000),3),sectors])
    return rows


def touch(moon,sc,offset,smoke,previous,folder):
    sc.frame_set(offset+105)
    graph=bpy.context.view_layer.depsgraph
    body=sc.objects[eva.BODY]
    arm=sc.objects['Armature']
    hand=arm.pose.bones['mixamorig:LeftHand']
    post=sc.objects[eva.POST]
    data=body.data
    p=eva.located(body.evaluated_get(graph).data,moon.root.matrix_world.inverted()@body.matrix_world)
    shins=p[:,2]<.435
    soles=p[:,2]<.011
    z=p[soles]
    dz=z[:,2]-moon.field.sample(z[:,0],z[:,1])
    boots=[]
    for ids in (z[:,0]<-.57,z[:,0]>=-.57):
        boots.append(dict(extent_mm=range_of(dz[ids]*1000.),contact=int((dz[ids]<0.).sum())))
    lm=module_feet(moon)
    tags=['Palm','Thumb','Index','Middle','Ring','Pinky']
    mapping=[g.name.split('LeftHand')[-1] if 'LeftHand' in g.name else '-' for g in body.vertex_groups]+['-']
    group=np.array([max([(g.weight,g.group) for g in v.groups if mapping[g.group]!='-'] or [(-1,-1)])[1]
                    for v in data.vertices])
    labels=np.array([tags.index(x.rstrip('0123456789') or 'Palm') if x!='-' else -1 for x in mapping])[group]
    glove_idx,glove_faces=subset(tri(data),(np.hypot(*p[:,:2].T)<.198)&(p[:,2]>1.1))
    rim=moon.flag.data
    allpoints=eva.raw(rim).astype(float)
    shaft=allpoints[:,2]
    shaft_idx,shaft_faces=subset(tri(rim),(shaft>1.211)&(shaft<1.639)&(allpoints[:,0]<.13))
    flagtree=tree(allpoints[shaft_idx],shaft_faces)
    edge_idx=np.unique(np.vstack([glove_faces[:,[0,1]],glove_faces[:,[1,2]],glove_faces[:,[2,0]]]),axis=0)
    edges=glove_idx[edge_idx]
    mark=labels[edges].max(axis=1)
    indices=[np.flatnonzero(mark==j) for j in range(len(tags))]
    track=[]
    first=None
    leg_room=[]
    hits=[]
    worst=0.
    error=[]
    shadow={}
    times=sorted(set(range(0,241))|{i/4 for i in range(338,543)}|{i/8 for i in range(784,956)})
    for n in times:
        sc.frame_set(offset+int(n),subframe=n%1.)
        rg=moon.root.matrix_world.inverted()
        cam=moon_path.inverse(moon.root,sc.camera.matrix_world)
        lens=sc.camera.data.lens
        o=body.evaluated_get(graph)
        pos=eva.located(o.data,rg@o.matrix_world)
        tip=rg@post.matrix_world
        tip_z=tip.translation.z
        # 対象の三角形を包む全頂点が各フレームで画面の同じ一辺の外にあること。
        w=window(pos[shins],cam,lens)
        a,b=w.min(0),w.max(0)
        margin=float(max(-b[0],a[0]-1.,-b[1]*.5625,(a[1]-1.)*.5625)*1280)
        if n<124.:
            leg_room.append((margin,n))
        if first is None and margin<=0.:
            first=n
        worst=max(worst,float(np.linalg.norm(z-pos[soles],axis=1).max()))
        grip=eva.located(o.data,post.matrix_world.inverted()@o.matrix_world)
        g,h=grip[edges[:,0],:2],grip[edges[:,1],:2]
        d=h-g
        r=np.clip(-(d*g).sum(axis=1)/np.maximum(1e-12,(d*d).sum(axis=1)),0.,1.)
        gap=(np.linalg.norm(g+r[:,None]*d,axis=1)-pennant.RADIUS)*1000.
        ids=np.argmin(gap)
        samples=grip[edges[:,0]]+r[:,None]*(grip[edges[:,1]]-grip[edges[:,0]])
        # 各部位の近接辺を元の竿の三角面へ投影。円柱の外接半径だけで浮きを判断しない。
        dist=[min(flagtree.find_nearest(samples[i])[3] for i in ix[np.argsort(gap[ix])[:9]])*1000.
              for ix in indices]
        hand_error=(rg@(arm.matrix_world@hand.head)-tip.translation-moon.wrist).length*1000
        overlap=flagtree.overlap(tree(grip[glove_idx],glove_faces))
        if overlap or gap[ids]<0.:
            hits.append([n,len(overlap),float(gap[ids])])
        facing=eva.alignment(graph,sc,sc.camera.matrix_world)
        if n in (96,104,105,106,114,123):
            shadow[str(n)]=[projection(moon.field,tip@Vector(p),cam,lens) for p in
                      ((0.,0.,2.4),(0.,0.,1.618),(1.173,0.,1.634),(1.172,0.,2.281))]
        track.append(dict(frame=n,shaft_z=tip_z,flag=window(np.array([list(tip.translation)]),cam,lens)[0].tolist(),
                  leg_margin_px=margin,edge_mm=float(gap[ids]),grip_mm=dist,wrist_mm=hand_error,**facing))
    contact=next(row for row in track if row['frame']==105)
    if (first is None or first<124 or min(leg_room)[0]<3. or not .25<contact['flag'][0]<.66
            or not .38<contact['flag'][1]<.86 or abs(contact['shaft_z'])>.00005):
        error.append('靴と竿の順序')
    if hits or worst>.00008 or any(not x['contact'] for x in boots):
        error.append('手か足の接触')
    # 旗全体の四隅が接地と飛砂の間に収まり、天井や起伏でつぶれないこと。
    for instant in ('104','105','106','114','123'):
        xy=np.array([v['xy'] for v in shadow[instant]])
        if (xy.min()<.02 or xy.max()>.989 or np.ptp(xy[:,0])<.199
                or xy[1,1]-xy[0,1]<.05 or xy[2,1]-xy[3,1]<.036):
            error.append('旗影の投影 '+instant)
    if len(lm)!=4 or any(k[2]<230 or k[4]<12 for k in lm):
        error.append('着陸船の脚')
    motion=moon.throw.cloud.metrics()
    if max(motion['first_mm'],motion['second_mm'],motion['rest_mm'])>.001 or motion['gravity_error']>1.e-6:
        error.append('弾道誤差')
    if previous['smoke']!=smoke or previous['film_clock']!=offset:
        error.append('煙の再現')
    report=dict(samples=len(times),origin=mat(moon.root.matrix_world),sole=boots,leg_min=min(leg_room),
            first_boot=first,feet=lm,pad_mm=worst*1000.,contact=contact,shadow=shadow,rays=moon.rays,
            dust=motion,smoke=smoke,intersections=hits,glove_vertices=len(glove_idx),shin_vertices=int(shins.sum()),
            flag_vertices=len(allpoints),grip={k:range_of([r['grip_mm'][j] for r in track]) for j,k in enumerate(tags)})
    for k in ('wrist_mm','torso','camera','edge_mm','shaft_z'):
        report[k]=range_of([r[k] for r in track])
    if (report['torso'][0]<.68 or report['edge_mm'][1]>1.2 or report['wrist_mm'][1]>.2
            or any(r[1]>1.9 for r in report['grip'].values())):
        error.append('手袋の浮きまたは殻の前後')
    report.update(errors=error,verdict='FAIL' if error else 'PASS',track=track)
    (folder/'touch.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    if error:
        raise ValueError(error)
    print('LUNAR',len(track),contact,first,flush=True)
