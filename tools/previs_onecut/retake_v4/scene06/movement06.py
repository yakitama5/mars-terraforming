"""静止撮影前の検査。骨の式だけでなく実変形後の外面で柱・通信・接地を比較する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base06 import *
from touch06 import *
from seat06 import axial
import bpy,mathutils,eva,pennant,regolith,lunar_stage,rig06,camera_trace,camera06,shoot06
from transfer03 import array_hash
from mathutils import Matrix,Vector
def topology(mesh):
    mesh.calc_loop_triangles()
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    return tri
def box(p):
    return np.stack((p.min(0),p.max(0)))
def line(m):
    h=np.array(m);h[:3,3]/=S
    return h
def project(p,cam):
    local=(p-np.array(cam['position_m'])/S)@np.array(cam['camera_world'])[:3,:3]
    return np.array([640.,360.])+np.array([1280.,-720.])*.5*local[...,:2]/-local[...,2:3]*np.asarray(cam['projection']).diagonal()[:2]
def fixed_points():
    f=Floor()
    anchors=[]
    for x,y in [(-.093,.037),(-.057,.15),(.014,.086),(.14,-.031),(.057,-.092),(.217,.186),(.229,.004),(.116,.061),(.285,.26)]:
        p=np.array([x,y,f.sample(x,y)])
        pix=project(p,camera06.a0)
        if min(pix)>0 and np.all(pix<[1280,720]):anchors.append(p)
    assert len(anchors)>=5,len(anchors)
    return np.array(anchors)
def fixed_check(sc,folder):
    p=fixed_points()
    summary={}
    for x,y,aspect in [(1280,720,1.),(854,480,1281/1280)]:
        rd=sc.render;rd.resolution_x=x;rd.resolution_y=y;rd.pixel_aspect_y=aspect
        samples=[]
        for j in range(-130,755):
            row=camera_trace.sample(sc,j/8,0,G0)
            if j==-130:
                init=row
                base=project(p,row)*[x/1280,y/720]
            bad=[k for k,v in row.items()if v!=init[k]and k not in ('frame','time_s','global_time_s','relative_frame')]
            assert not bad,(j,bad)
            delta=np.linalg.norm(np.subtract(row['position_m'],init['position_m']))*1000
            proj=np.linalg.norm(project(p,row)*[x/1280,y/720]-base,axis=1).max()
            samples.append([j/8,delta,proj])
        samples=np.asarray(samples)
        assert not samples[:,1:].any()
        summary[str(y)]=dict(count=len(samples),baseline=init,probes=p.tolist(),pixels=base.tolist(),max_mm=samples[:,1].max(),max_px=samples[:,2].max(),measures=samples.tolist())
        print('VERIFIED FIX',x,y,len(samples),samples[:,1:].max(),flush=True)
    rd.resolution_x=1280;rd.resolution_y=720;rd.pixel_aspect_y=1.
    dump(folder/'fixed.json',summary)
def setup(sc,folder,full):
    shoot06.configure(sc)
    z=read(DIR/'geometry.json')['z']
    hand,flag,rays,paths=rig06.bake(sc,z)
    cam=camera06.bake(sc,folder)
    if full:fixed_check(sc,folder)
    root=regolith.attach(sc,None,None,'Selenographic datum')
    root.scale=(S,S,S)
    root.rotation_mode='QUATERNION'
    for k in eva.CREW:sc.objects[k].parent=root
    sc.frame_set(94);sc.view_layers[0].update()
    pilot=sc.objects[eva.BODY]
    tri=topology(pilot.data)
    ftri=topology(flag.data);fp=eva.raw(flag.data)
    hit=collision(fp,ftri)
    dump(folder/'contact.json',hit)
    print('VERIFIED penetration',hit['error_mm'],hit['last_air'],hit['first_contact'],flush=True)
    all_groups=np.array([g.name.split(':')[-1]for g in pilot.vertex_groups])
    w=np.zeros((len(pilot.data.vertices),len(all_groups)),'f')
    for v in pilot.data.vertices:
        for g in v.groups:w[v.index,g.group]=g.weight
    labels=all_groups[w.argmax(1)]
    postBVH=exact_bvh(fp,ftri)
    p=eva.located(pilot.data,pilot.matrix_world)/S
    chest=(p-B['Spine2'])@rz(-65.)
    unitmask=(chest[:,0]>.177)&(abs(chest[:,1])<.136)&(chest[:,2]>.019)&(chest[:,2]<.243)
    torso=(abs(chest[:,1])<.163)&(p[:,2]>.42)&(p[:,2]<1.431)
    subs={'chest':submesh(unitmask,tri),'torso':submesh(torso,tri)}
    # 胸装置と脚、反対の手、腕の中ほどの交差。上腕と肩の接合は意図した接続なので離して比較。
    for s in SIDES:
        h=hand[s];ids=h['ids']
        h['tri']=remap(ids,tri,len(p)).tolist()
        h['edges']=edges=np.unique(np.sort(np.vstack([np.array(h['tri'])[:,sel]for sel in [[0,1],[1,2],[0,2]]]),axis=1),axis=0)
        h['zone']={};h['areas']={}
        for k in ['Palm','Thumb','Index','Middle','Ring','Pinky']:
            m=labels[ids]==s+'Hand'if k=='Palm'else np.char.startswith(labels[ids],s+'Hand'+k)
            h['areas'][k]=np.flatnonzero(m)
            h['zone'][k]=np.flatnonzero(m[edges].all(1))
        h['feet']=np.flatnonzero((p[:,2]<.102)&np.char.startswith(labels,s))
        arm=(np.char.startswith(labels,s+'ForeArm')|np.char.startswith(labels,s+'Hand'))
        subs[s+'Arm']=submesh(arm,tri)
        subs[s+'leg']=submesh((p[:,2]<.725)&np.char.startswith(labels,s),tri)
    np.savez(folder/'body.npz',points=p,tri=tri,weights=w,flag=fp,ft=ftri,**{s+k:v for s in SIDES for k,v in hand[s].items()if k not in ('tri','areas','zone')})
    dump(folder/'head.json',rays)
    hand[R]['panel']=tri[((chest[:,0]>.205)&(abs(chest[:,1]+.062)<.079)&(abs(chest[:,2]-.119)<.083))[tri].all(1)]
    return hand,subs,flag,postBVH,fp,ftri
def degrees(a,b):return float(np.degrees(np.arccos(np.clip(unit(a)@unit(b),-1.,1.))))
def verify(sc,folder,full):
    hand,subs,flag,postBVH,fp,ftri=setup(sc,folder,full)
    pilot=sc.objects[eva.BODY]
    arm=sc.objects['Armature']
    shell=sc.objects[eva.SHELL];glass=sc.objects[eva.GLASS]
    soil=read(DIR/'geometry.json')['z'];ground=Floor()
    stats=[];camera=[]
    checks=[0,10,40,72,85,93.75,94,94.25,95,110,121,130,134,138,143,149,153,154,155,155.5,157,159,161,163,165,167,169,171,173,175,177,179,181,183,185,188,190,192,194,196,198,201,204,206,207,207.5,*np.arange(208,219.01,.5),220,221,224,228,231,235,240,255,265,275,285,300,320,340,360,376]
    if full:checks=sorted(set(np.arange(-130,3011)/8)|set(np.arange(153*32,160*32+1)/32)|set(np.arange(169*32,176*32+1)/32)|set(np.arange(206*32,209*32+1)/32)|set(np.arange(218*32,221*32+1)/32))
    started=False
    for t in checks:
        cam=camera_trace.sample(sc,float(t),360,G0)
        if t*8==round(t*8):camera.append(cam)
        graph=bpy.context.evaluated_depsgraph_get()
        ob=pilot.evaluated_get(graph)
        p=eva.located(ob.data,ob.matrix_world)/S
        post=np.array(flag.matrix_world.translation)/S
        delta=post-planted(t,soil)
        P,D,M=pose(t,soil)
        joints={b.name.split(':')[-1]:np.array(arm.matrix_world@b.matrix)for b in arm.pose.bones}
        true={k:joints[k][:3,3]/S for k in P}
        state=dict(t=t,shaft=post.tolist(),shaft_error_mm=np.linalg.norm(delta)*1000,joints={k:p.tolist()for k,p in true.items()},
             pose_error_mm=max(np.linalg.norm(P[k]-true[k])for k in P)*1000,margin=M,head=mat(sc.objects[eva.HEAD].matrix_world),
             keys=[k.value for k in flag.data.shape_keys.key_blocks],action=array_hash(np.array(list(joints.values()))),geometry=array_hash(eva.raw(ob.data)),
             pixel={k:project(x,cam).tolist()for k,x in {**true,'shaft':post,'root':np.zeros(3),'Earth':np.array([24.,300.,48.5])}.items()})
        hands={}
        sleeve={}
        for s in SIDES:
            h=hand[s];ids=h['ids'];u=p[ids]-post
            projected=approach_triangles(u,h['edges'],h['zone'])
            handBVH=hands[s]=exact_bvh(u,h['tri'])
            overlap=handBVH.overlap(postBVH)
            radial=np.linalg.norm(u[:,:2],axis=1)
            evidence={k:dict(point=q.tolist(),radius_mm=(np.linalg.norm(q[:2])-.015865)*1000,gap_mm=postBVH.find_nearest(q.tolist())[3]*1000)for k,q in projected.items()}
            angles=[];lengths=[]
            for a,b,c in [('Arm','ForeArm','Hand'),('UpLeg','Leg','Foot')]:
                v=true[s+b]-true[s+a];w=true[s+c]-true[s+b]
                angles.append(degrees(v,w))
                lengths.extend([np.linalg.norm(v),np.linalg.norm(w)])
            wrist=true[s+'Hand']
            angles.append(degrees(wrist-true[s+'ForeArm'],joints[s+'Hand'][:3,:3]@np.linalg.inv(np.array(rig[s+'Hand']['rest'])[:3,:3])@glove[s][:,0]))
            boot=p[h['feet']]
            gap=boot[:,2]-ground.sample(*boot[:,:2].T)
            a,b=subs[s+'Arm']
            sleeve[s]=exact_bvh(p[a]-post,b)
            state[s]=dict(angles=angles,length=lengths,wrist=(wrist-post).tolist(),support=evidence,hit=len(overlap),
              inside=int((radial<.0158649).sum()),height=[float(u[:,2].min()),float(u[:,2].max())],boot_mm=gap.min()*1000,
              sole_count=int((gap<.0005).sum()),sole_point=boot[gap.argmin()].tolist(),boot_center=boot.mean(0).tolist())
        a,b=subs['torso'];body=exact_bvh(p[a]-post,b)
        close={}
        for s in SIDES:
            close[s+'hand_body']=len(hands[s].overlap(body))
            close[s+'forearm_body']=len(sleeve[s].overlap(body))
            close[s+'forearm_post']=len(sleeve[s].overlap(postBVH))
            a,b=subs[s+'leg'];leg=exact_bvh(p[a]-post,b)
            close[s+'arm_leg']=len(sleeve[s].overlap(leg))
        close['hands']=len(hands[L].overlap(hands[R]))
        close['sleeves']=len(sleeve[L].overlap(sleeve[R]))
        keys=('shell','lens')
        for k,n in zip(keys,(shell,glass)):
            current=n.evaluated_get(graph)
            if not started:
                co=eva.located(current.data,current.matrix_world)/S
                local=np.linalg.inv(np.array(sc.objects[eva.HEAD].matrix_world))
                prop=eva.raw(current.data)
                M0=local@np.array(current.matrix_world)
                scancache=globals().setdefault('scancache',{})
                scancache[k]=exact_bvh(prop@M0[:3,:3].T+M0[:3,3],topology(current.data))
            h=np.array(sc.objects[eva.HEAD].matrix_world)
            a,b=subs['torso']
            # 比較対象の近い部分だけを頭部座標へ移す。
            helmet=scancache[k];origin=h[:3,3]/S
            q=(p-origin)@(h[:3,:3]/S)
            for s in SIDES:
                ids=hand[s]['ids']
                close[s+k]=0 if np.linalg.norm(q[ids],axis=1).min()>.285 else len(helmet.overlap(exact_bvh(q[ids],hand[s]['tri'])))
            if k=='lens':
                a,b=subs['chest']
                close['glass_control']=len(helmet.overlap(exact_bvh(q[a],b)))
        started=True
        state['overlap']=close
        c=hand[R];a,b=subs['chest']
        panel=exact_bvh(p[a]-post,b)
        if 185<=t<=242:
            for name in ['Index','Thumb','Middle','Ring','Pinky','Palm']:
                pp=p[c['ids'][c['areas'][name]]]-post
                result=[panel.find_nearest(x)for x in pp.tolist()]
                idx=min(range(len(result)),key=lambda i:result[i][3])
                pt,n,tri,d=result[idx]
                state.setdefault('radio',{})[name]=dict(gap_mm=1000*d,hand=(pp[idx]+post).tolist(),unit=(np.array(pt)+post).tolist(),normal=list(n),triangle=tri,
                   local=((np.array(pt)+post-true['Spine2'])@(D['Spine2']@rz(-65.))).tolist(),pixel=project(np.array(pt)+post,cam).tolist())
            state['control_hit']=len(hands[R].overlap(panel))
            if 207.5<=t<=219.5:
                x=(p-P['Spine2'])@(D['Spine2']@rz(-65))
                q=x[c['ids']]
                current=q[np.array(c['tri'])]
                result=axial(current[current[:,:,0].min(1)<.234],x[c['panel']])
                state['seat']={'gap_mm':-result[0]*1000,'local':result[1:4],'pressure_mm':compression_pad(t)*1000}
        stats.append(state)
        if t in (0,85,94,121,130,143,153,155,159,163,169,177,183,188,193,200,204,206,207,208,212,219,220,223,230,243,275,340,360):
            np.save(folder/f'{int(t)}.npy',p)
        if (not full and t in [0,94,143,154,155,190,208,219,230,275,360])or(full and t%30==0):
            print('STEP contact',t,round(state['pose_error_mm'],5),[state[s]['hit']for s in SIDES],[round(state[s]['boot_mm'],5)for s in SIDES],
                 [round(e['gap_mm'],3)for e in state.get('radio',{}).values()],{k:v for k,v in close.items()if v},flush=True)
    dump(folder/'data.json',stats)
    if full:dump(folder/'edge.json',camera_trace.measure(camera,N))
    dump(folder/'camera.json',camera)
    print('VERIFIED samples',len(stats),flush=True)
if __name__=='__main__':
    folder,args=start()
    verify(lunar_stage.prepare(bpy.context.scene),folder,args==['full'])
