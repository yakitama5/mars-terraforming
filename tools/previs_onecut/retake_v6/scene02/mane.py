"""I02i。先頭の狩人のなめし革と、耳の周囲に生える短い冬毛。"""
import bpy
import numpy as np
import grip
from mathutils import Vector
from footing import FUR,get_xyz
from underfur import scalar,step
import mane_patch
from daylight import feed
from materials import Shader,material

def tailoring(points):
    # 原型の左右の重なりは貫通させず、縁の厚みが読めるよう共通の変形場を与える。
    x,y,z=points.T*1000.
    r=-y
    inside=step((r-76)/30)*step((190-r)/30)
    inlay=step((x+61)/24)*step((70-x)/28)*step((z-423)/26)*step((544-z)/33)*inside
    # 留め具から斜めに落ちる折りとゆるく垂れた裾。元の折り返しの外側ほど反らせる。
    u=x-.19*(z-465)
    lip=450+.0065*(x-1)**2-1.8*np.sin(.143*x)
    ridge=np.exp(-((z-lip)/16)**2)
    roll=step((r-105+.36*(z-473)+.003*(x-14)**2)/31)
    fold=.5+.5*np.cos((u+19)*.102+.45*np.sin(z*.087))
    dr=(3.6+8.7*fold+ridge*4.5)*(.32+.68*roll)
    dx=4*np.sin((z-449)*.091)*np.exp(-((x+34)/18)**2)
    dz=-8*np.exp(-((x+9)/20)**2)*np.exp(-((z-450)/38)**2)+3*np.sin(.143*x)*ridge
    delta=np.column_stack((dx,-dr,dz))*inlay[:,None]/1000
    return delta, inlay, ridge, fold, roll

def seams(p,delta,tri):
    # 元の細長い三角形は中間点を両端の動きへ寄せ、面の裏返りを防ぐ。
    touched=np.any(delta!=0,axis=1)
    subset=tri[touched[tri].any(1)]
    ids,link=np.unique(subset,return_inverse=True)
    _,back,copies=np.unique(p[ids],axis=0,return_index=True,return_inverse=True)
    copies=copies.ravel()
    faces=copies[link].reshape(-1,3)
    q=p[ids[back]].astype(float)
    d=delta[ids[back]].astype(float)
    def n(pts):
        a,b,c=pts[faces].transpose(1,0,2)
        v=np.cross(b-a,c-a)
        return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-14)
    unit=n(q)
    for _ in range(3):
        for tr in faces[(unit*n(q+d)).sum(1)<.52]:
            j=np.linalg.norm(q[tr]-q[np.roll(tr,-1)],axis=1).argmax()
            a,b,c=np.roll(tr,-j)
            u=q[b]-q[a]
            t=np.clip((q[c]-q[a])@u/max(u@u,1.e-18),0.,1.)
            d[c]=.12*d[c]+.88*((1-t)*d[a]+t*d[b])
    delta[ids]=d[copies]

def hem(obj):
    mesh=obj.data
    p=get_xyz(mesh.vertices)
    delta,mask,ridge,fold,roll=tailoring(p)
    seams(p,delta,grip.faces(obj))
    # 留めの内側に元からあった2組の交差を解く。mane_relief.py の変位をUV分割の全複製へ。
    for pos,offset in (
       ( (1.2518, -128.7841, 452.0414) , (-0.03342, -0.14092, 0.05942) ),
       ( (2.477, -129.3792, 451.309) , (0.07359, 0.28028, -0.08006) ),
       ( (3.465, -129.3792, 450.363) , (-0.04026, -0.14309, 0.02206) ),
       ( (4.1466, -129.7607, 449.5695) , (-0.00764, 0.00282, -0.02575) ),
       ( (5.0235, -130.2642, 448.593) , (0.0048, -0.00239, 0.01478) ),
       ( (5.6367, -130.6457, 447.6469) , (0.00242, 0.004, 0.00877) ),
    ):
        ids=np.flatnonzero(np.linalg.norm(1000*p-pos,axis=1)<.015)
        assert len(ids)>0
        delta[ids]+=np.array(offset)*.001
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            key.data.foreach_set('co',(get_xyz(key.data)+delta).astype('f').ravel())
    mesh.vertices.foreach_set('co',(p+delta).astype('f').ravel())
    mesh.update()
    scalar(mesh,'Deerskin',mask)
    scalar(mesh,'Deerskin highlights',.4*fold+.35*ridge+.25*roll)
    mat=obj.active_material.copy()
    obj.active_material=mat
    s=Shader(mat.node_tree)
    bs=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    leather=s.node('Attribute',attribute_name='Deerskin').outputs['Fac']
    relief=s.node('Attribute',attribute_name='Deerskin highlights').outputs['Fac']
    xyz=s.node('TexCoord').outputs['Generated']
    cut=s.noise(s.vec('MULTIPLY',xyz,(1.2,1.4,.65)),68,3,.6,.23)
    salt=s.range(s.add(relief,s.mul(.44,cut)),.46,1.12)
    tint=s.mix(salt,(.54,.46,.37),(1.72,1.61,1.42))
    grain=s.set(s.node('Bump'),Strength=s.mul(leather,.45),Distance=.0011,Height=cut,Normal=feed(bs,'Normal'))
    base=feed(bs,'Base Color')
    s.set(bs,Base_Color=s.mix(leather,base,s.vec('MULTIPLY',base,tint)),Normal=grain.outputs[0],
          Roughness=s.mix(leather,feed(bs,'Roughness'),s.range(cut,.24,.81,.59,.79)),
          Sheen_Weight=s.add(feed(bs,'Sheen Weight'),s.mul(.14,leather)))
    return dict(name=obj.name,drape=mane_patch.lift(obj,p,mask),moved=int(((p+delta)!=p).any(1).sum()),max_mm=float(1000*np.linalg.norm(delta,axis=1).max()*obj.matrix_world.to_scale().x))

EAR='Mammoth • russet ear fringe'
LIGHT='Low sun • through the ear guard hairs'
DIRECTION=(.85,.13,.51)

def ear_material():
    mat,s,out=material(EAR)
    shade=s.node('Attribute',attribute_name='Autumn shade').outputs['Fac']
    tone=s.range(shade,.05,.95)
    color=s.mix(tone,(.037,.013,.005),(.354,.163,.056))
    shell=s.set(s.node('BsdfPrincipled'),Base_Color=color,Roughness=.71,
                Sheen_Weight=.21,Sheen_Tint=(.55,.37,.20),Specular_IOR_Level=.22)
    # 光源側に抜ける細い先端ほど薄くする。自己発光にはしない。
    back=s.node('BsdfTranslucent',color)
    mix=s.node('MixShader',s.range(shade,.18,.85,.09,.39),shell.outputs[0],back.outputs[0])
    s.out(out,'Surface',mix.outputs[0])
    return mat

def sites(skin,xyz):
    x,y,z=xyz.T
    # 右耳（画面右）、こめかみと頬の境界だけに散らす。耳の内側からは生やさない。
    candidates=np.flatnonzero((x>.155)&(x<.313)&(z>.487)&(z<.684)&(y<-.009))
    x,y,z=xyz[candidates].T
    density=(step((x-.155)/.05)*step((.313-x)/.029)*step((z-.487)/.045)
             *step((.684-z)/.044)*step((-y-.009)/.027))
    rng=np.random.default_rng(90235)
    pick=rng.random(len(candidates))<density*.87
    ids=candidates[pick]
    valid,rows=mane_patch.reference(skin,xyz,ids)
    ids=ids[valid]
    return ids,rows

def ear(sc):
    from pathlib import Path
    import json
    skin=sc.objects[FUR].parent
    xyz=get_xyz(skin.data.vertices)
    ids,rows=sites(skin,xyz)
    data=json.loads((Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/mane01/roots.json').read_text())
    ok=~np.isin(ids,data['reject'])
    ids,rows=ids[ok],rows[:,ok]
    n=len(ids)
    assert n==data['accepted']
    rng=np.random.default_rng(19302)
    x,y,z=xyz[ids].T
    density=(step((x-.155)/.05)*step((.313-x)/.029)*step((z-.487)/.045)
             *step((.684-z)/.044)*step((-y-.009)/.027))
    # 寝た下毛と浮き出る長毛で一束を作る。根の近い毛は流れと明るさを共有する。
    wave=np.sin(151*x-115*y+61*z+1.4*np.cos(81*y+74*x))
    fan=.5*wave+.5*np.sin(223*x+89*z-77*y)
    outer=rng.random(n)<(.22+.135*fan)
    size=(.027+.007*wave+.004*fan)*rng.uniform(.71,1.19,n)*np.where(outer,1.31,.83)
    size*=.32+.68*density**.4
    size=.044*np.tanh(size/.044)
    flow=np.column_stack((-.6+.56*fan,-.36+.47*wave,-1+.24*fan))
    flow+=rng.normal(0.,.143,flow.shape)
    flow/=np.linalg.norm(flow,axis=1)[:,None]
    # 側面の房は耳の下へ巻き込み、表面の運動をGNで法線に投影する。
    t=np.array([0.,.21,.48,.76,1.])[None,:,None]
    twist=np.column_stack((-flow[:,2],.37*wave,flow[:,0]))
    path=(t*flow[:,None,:]+np.sin(t*3.75)*twist[:,None,:]*fan[:,None,None]*.193)*size[:,None,None]
    width=rng.uniform(.00056,.00129,n)*np.where(outer,.75,1.)
    axis=rng.normal(size=flow.shape)
    axis=np.cross(flow,axis)
    axis/=np.linalg.norm(axis,axis=1)[:,None]
    lateral=(1-.986*t**1.53)*axis[:,None,:]*width[:,None,None]
    rise=np.sin(t[0,:,0]*2.27)*size[:,None]*np.where(outer,.47,.31)[:,None]-.00014
    shade=.117+(.145*fan+rng.normal(0.,.095,n))[:,None]+t[0,:,0]*.615+.101*outer[:,None]
    gain,sway,sizes=mane_patch.fringe(xyz,ids,path,lateral,rise,shade,t,rng)
    strands=np.stack([path-lateral,path+lateral],axis=2).reshape(-1,3)
    polys=(np.arange(n)[:,None,None]*10+2*np.arange(4)[None,:,None]+np.array([0,1,3,2])).reshape(-1,4)
    mesh=bpy.data.meshes.new(EAR)
    mesh.from_pydata((strands+np.repeat(xyz[ids],10,axis=0)).tolist(),[],polys.tolist())
    mesh.attributes.new('Root vertex','INT','POINT').data.foreach_set('value',np.repeat(ids,10).astype('i'))
    mesh.attributes.new('Path','FLOAT_VECTOR','POINT').data.foreach_set('vector',strands.astype('f').ravel())
    scalar(mesh,'Free tips',gain)
    mesh.attributes.new('Ear sway','FLOAT_VECTOR','POINT').data.foreach_set('vector',sway.astype('f').ravel())
    scalar(mesh,'Rise',np.repeat(rise,2))
    scalar(mesh,'Autumn shade',np.repeat(shade,2))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(polys),bool))
    mesh.materials.append(ear_material())
    mesh.update()
    obj=bpy.data.objects.new(EAR,mesh)
    for group in sc.objects[FUR].users_collection:group.objects.link(obj)
    obj.parent=skin
    mane_patch.attach(obj,skin,rows)
    for f,state in [(489,True),(490,False)]:
        obj.hide_render=state
        obj.keyframe_insert('hide_render',frame=f)
    data=bpy.data.lights.new(LIGHT,'SUN')
    data.angle=.33
    data.energy=4.8
    data.color=(1.,.79,.54)
    lamp=bpy.data.objects.new(LIGHT,data)
    sc.collection.objects.link(lamp)
    lamp.rotation_euler=Vector(DIRECTION).to_track_quat('Z','Y').to_euler()
    lamp.visible_volume_scatter=False
    lamp.visible_glossy=False
    receivers=bpy.data.collections.new(LIGHT)
    receivers.objects.link(obj)
    lamp.light_linking.receiver_collection=receivers
    return dict(receiver=obj.name,hairs=n,bundles=sizes,outer=int(outer.sum()),power=data.energy,direction=DIRECTION)

def install(sc):
    arm,_,body,_=next(grip.actors(sc))
    return dict(leading=hem(body),ear=ear(sc),thigh=thigh(arm),cuff=mane_patch.comb(sc))

def thigh(arm):
    """先行者の遊脚。始終端の生キーと他の区間を保ち、正規化した回転同士を補間する。"""
    start,end=681.75,682.
    path=arm.pose.bones['R_Thigh'].path_from_id('rotation_quaternion')
    ad=arm.animation_data
    source=ad.action
    slot=ad.action_slot.identifier
    action=source.copy()
    ad.action=action
    ad.action_slot=next(s for s in action.slots if s.identifier==slot)
    bag=action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    curves=[bag.find(path,index=i) for i in range(4)]
    points=[]
    for fc in curves:
        a,b=[p for p in fc.keyframe_points if start<=p.co.x<=end]
        assert a.co.x==start and b.co.x==end and a.interpolation=='LINEAR'
        points.append((a,b))
    p,q=np.array([[a.co.y,b.co.y] for a,b in points]).T
    h,k=np.linalg.norm(p),np.linalg.norm(q)
    assert 0<h<.0001 and k>.6 and p@q>0
    # P(t)=((1-t)h+tk)((1-t)p/h+tq/k) を三次に次数上げする。
    # 回転方向は nlerp、長さは旧両端の線形補間。端点から外へハンドルを出さない。
    middle=p*(k/h)+q*(h/k)
    for i,(fc,(a,b)) in enumerate(zip(curves,points)):
        a.interpolation='BEZIER'
        a.handle_left_type=a.handle_right_type=b.handle_right_type='FREE'
        b.handle_left_type='FREE'
        a.handle_right=((start*2+end)/3,(p[i]+middle[i])/3)
        b.handle_left=((start+end*2)/3,(q[i]+middle[i])/3)
        fc.update()
    values=np.array([[fc.evaluate(t) for fc in curves] for t in np.linspace(start,end,2049)])
    target=np.linspace(p/h,q/k,len(values))
    unit=lambda x:x/np.linalg.norm(x,axis=1,keepdims=True)
    error=np.linalg.norm(unit(values)-unit(target),axis=1).max()
    assert error<.00001 and np.array_equal(values[[0,-1]],np.stack([p,q]))
    return dict(action=action.name,channel=path,start=start,end=end,source_norm=[h,k],max_error=error)
