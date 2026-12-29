from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

"""実物の外形と支持面を1/4枚ずつ比較する。首輪の縫い込みと独立した手を別々に記録。"""
from stage07 import *
import orbital_checks as oc,eva,thrusters
from lunar_checks import tree,tri,subset
def labels(ob):
    g=[v.name.split(':')[-1] for v in ob.vertex_groups]
    return np.array([g[max(p.groups,key=lambda x:x.weight).group] if p.groups else '-' for p in ob.data.vertices])
def pick(a,faces,body):
    return {k:subset(faces,v)for k,v in a.items()if np.any(v)}
def samples(obs,indices):
    return {k:tree(obs[i],a) for k,(i,a) in indices.items()}
def joints(arm):
    result={}
    for b in arm.pose.bones:
        k=b.name.split(':')[-1]
        if k in ['Head','Neck','Spine2','Hips']or k.startswith(('Left','Right')):
            q=b.matrix_basis.to_quaternion()
            result[k]=degrees(2*atan2(V(q.xyz).length,abs(q.w)))if hasattr(q,'xyz')else degrees(2*atan2(V((q.x,q.y,q.z)).length,abs(q.w)))
    return result
def measure(shot,seat):
    ship=shot.ship;stage=shot.stage
    shot.settle(121 if seat else 16,seat)
    pilot=ship.cabin[0]if seat else stage.body
    arm=ship.pilot if seat else stage.arm
    dg=bpy.context.evaluated_depsgraph_get()
    xyz,faces=oc.geometry([pilot],dg,M.Scale(1./S,4))
    s=labels(pilot)
    assert len(s)==len(xyz)
    group={}
    hands={}
    for j,k in enumerate(['Left','Right']):
        for zone,parts in [('arm',['Hand','ForeArm']),('hand',['Hand']),('ankle',['Foot','Toe']),('leg',['UpLeg','Leg','Foot','Toe'])]:
            group[k+zone]=np.logical_or.reduce([np.char.startswith(s,k+p)for p in parts])
        hands[k]=np.array([v.index for v in pilot.data.vertices if any(k+'Hand'in pilot.vertex_groups[g.group].name and g.weight>.15 for g in v.groups)],int)
    group['trunk']=np.isin(s,['Hips','Spine','Spine1','Spine2','Neck'])
    ids=pick(group,faces,pilot)
    print('STEP subset',seat,len(xyz),{k:len(i)for k,(i,_)in ids.items()},flush=True)
    out=[];statics={}
    if seat:
        inv=oc.metric(ship.root.evaluated_get(dg))
        for key in ['Arm support 0','Arm support 1','cabin_seat','cockpit_hull','cabin_console','Flight director | gimbal','AUR_console_screen','Cabin floor',*(k for k in ship.items if k.startswith('AUR_glass'))]:
            statics[key]=tree(*oc.geometry(oc.mesh(ship.items,key),dg,inv))
    else:
        statics['flag']=tree(*oc.geometry([stage.flag],dg,M.Scale(1./S,4)))
    frames=np.arange(275,1169)/4 if seat else np.arange(0,463)/4
    if seat:frames=np.r_[frames,np.arange(300,561,10),560.25]
    for f in frames:
        shot.sc.frame_set(int(f),subframe=f%1)
        dg=bpy.context.evaluated_depsgraph_get()
        inv=oc.metric(ship.root.evaluated_get(dg))if seat else M.Scale(1./S,4)
        obj=pilot.evaluated_get(dg)
        p=eva.located(obj.data,inv@obj.matrix_world)
        whole=tree(p,faces)
        active=samples(p,ids)
        def cross(a,b):return len(active[a].overlap(active[b]))
        collisions={k:len(v.overlap(whole))for k,v in statics.items()}
        separate={a+'-'+b:cross(a,b)for a,b in [('Leftarm','Rightarm')]+[(k+'arm',target)for k in ['Left','Right']for target in ['trunk','Leftleg','Rightleg']]}
        head,glass=[tree(*oc.geometry([o],dg,inv))for o in [stage.shell,stage.glass]]
        seam=head.overlap(whole)
        neck=np.array(inv@stage.head.matrix_world.translation)
        sleeve={k:len(head.overlap(active[k+'arm'])) for k in hands}
        rim=np.linalg.norm((p[faces[[b for a,b in seam]]].reshape(-1,3)-neck),axis=1)if seam else np.array([0.])
        # 硬い殻と下縁、肩の取付部は開口より下。金面と身体の射線の間に殻があるかも調べる。
        contact=glass.overlap(whole)
        hits=np.unique([j for _,j in contact])
        union=np.unique(faces[hits.astype(int)])
        H=(inv@stage.head.evaluated_get(dg).matrix_world)
        joints0=(p[union]-np.array(H.translation))@np.array(H)[:3,:3]
        eye=inv@shot.cam.evaluated_get(dg).matrix_world.translation
        cam_sep=[head.ray_cast(eye,V(a)-eye,(V(a)-eye).length)[0]is not None for a in p[union]]
        rim0=dict(total=len(union),visible_without_shell=int(len(union)-sum(cam_sep)),labels=np.unique(s[union]).tolist(),bounds=[joints0.min(0).tolist(),joints0.max(0).tolist()]if len(union)else None)
        row=dict(f=f,rim=rim0,overlap=collisions,independent=separate,visor=len(glass.overlap(whole)),shell_arms=sleeve,
            seam=[len(seam),float(rim.min()),float(rim.max())],joints=joints(arm.evaluated_get(dg)))
        if seat:
            for j in range(2):
                key='Arm support '+str(j)
                statics[key]=tree(*oc.geometry(oc.mesh(ship.items,key),dg,inv))
                collisions[key]=len(statics[key].overlap(whole))
            row['glove_mm']={k:min(statics['Arm support '+str(j)].find_nearest(v)[3]for v in p[hands[k]])*1000. for j,k in enumerate(hands)}
        else:
            row['feet']={k:p[group[k+'ankle']].mean(0).tolist() for k in hands}
            row['hands']={k:p[hands[k]].mean(0).tolist()for k in hands}
        out.append(row)
        if not f%25:print('STEP seat',seat,f,collisions,separate,row['seam'],flush=True)
    seal(shot.folder/('seated.json'if seat else 'standing.json'),out)
def flame(shot):
    shot.settle(272,True)
    engines=shot.ship.engines
    basis=oc.metric(shot.ship.root)@engines.volume.matrix_world
    assert max(abs(s-1.)for s in basis.to_scale())<1.e-6 and abs(basis.translation.y+18)<1.e-5
    jets=[]
    for f in range(69,561):
        shot.sc.frame_set(f)
        ctl=shot.ship.update(shot.sc,40+f,False,'')
        mars=shot.mars.update(40+f,shot.cam,False,False)
        jets.append(dict(f=f,drive=ctl,planet=mars,lights=[o.data.energy for o in engines.lights],plumes=[[v.default_value,z.default_value]for _,v,z in engines.jets]))
    seal(shot.folder/'flame.json',dict(basis=mat(basis),limits=[thrusters.START,thrusters.LENGTH,thrusters.RING],rows=jets,code=code()))
if __name__=='__main__':
    folder,args=start()
    shot=Stage(folder)
    for action in args or ['ground','seat','engine']:
        if action=='engine':flame(shot)
        else:measure(shot,action=='seat')

