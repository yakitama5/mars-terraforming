"""既存の走者の接地位相を合わせ、三本の槍と腕を別々の目標へ校正。"""
from mammoth import *
import math
from flight import key,curve
import stride,hunt,grip,carry,run_cycle
from retime import curves

STRIDES=[45.2,44.4,43.4]
TARGET=[710.,718.5,724.]
LAG=[5.50,7.95,8.7]
SIDES=[.10,1.45,-1.04]
PACE=[4.29,4.33,4.41]


def clock(sc):
    actors=[sc.objects[f'Armature.{i:03}'] for i in (1,2,3)]
    samples={}
    for i,arm in enumerate(actors):
        start,period=arm['run_clock']
        times=[start+period*k/128 for k in range(128)]
        data=stride.positions(sc,[arm],times)[arm.name]
        values=[(item[1]['toe']-item[0]['toe']).z for item in data]
        samples[arm.name]=times[int(np.argmax(values))]
        print('PHASE',arm.name,start,period,samples[arm.name],max(values),flush=True)
    def aligned(arm,f):
        i=int(arm.name[-1])-1
        return samples[arm.name]+(f-TARGET[i])*arm['run_clock'][1]/STRIDES[i]
    return aligned


def terrain_setup(sc):
    # 古いマンモスの移動・ポーズ・シェイプを先に切断。リタイムの対象は原板の環境と走者。
    clear(sc)
    hunt.optimize(sc)
    hunt.link_meadow()
    sc['continue_to']=GUARD+33
    stride.motion_clock=clock(sc)
    hunt.retime(sc)
    del sc['continue_to']
    # 新軌道で先頭が左端から入るF574までに全員を出す。旧版の表示切替はF585近辺。
    for arm,sensor,skin,wood in grip.actors(sc):
        for o in {arm.parent,arm,*arm.parent.children_recursive,sensor,*sensor.children_recursive}:
            if not o.animation_data or not o.animation_data.action:continue
            for c in curves(o.animation_data.action):
                if c.data_path not in ('hide_viewport','hide_render'):continue
                for k in c.keyframe_points:
                    if 490<k.co.x<608:
                        k.co.x-=55
                        k.handle_left.x-=55
                        k.handle_right.x-=55
                c.update()
    hunt.hoof_light(sc)
    print('RETIMED',sc.frame_end,flush=True)


def plant(sc):
    for i,letter in enumerate('ABC'):
        root=sc.objects['Hunter '+letter]
        arm=sc.objects[f'Armature.{i+1:03}']
        for fc in list(curves(root.animation_data.action)):
            if fc.data_path in ('location','delta_location','rotation_euler','rotation_quaternion'):
                bag=root.animation_data.action.layers[0].strips[0].channelbag(root.animation_data.action_slot)
                bag.fcurves.remove(fc)
        root.rotation_mode='XYZ'
        root.rotation_euler=(0,0,atan2(D.y,D.x))
        root.delta_location=(0,0,0)
        for f in range(FIRST,sc.frame_end+18):
            t=(f-TARGET[i])*2*tau/STRIDES[i]
            p=Vector((-.247,-1.037,-24))+D*(PACE[i]*(f-STRIKE)/30-LAG[i])+R*(SIDES[i]+.037*sin(t))
            p.z-=ground(p)
            key(root,f,location=p)
            key(root,f,delta_location=(0.,0.,.008+.043*sin(t)**2))
        for name,pitch,twist,delay in [('Waist',(-8.,-9.,4.)[i],(5.,9.,6.)[i],.16),
                                       ('Spine02',(1.,-2.,4.)[i],(6.,8.,5.)[i],.44),
                                       ('Head',(-7,-3,-9)[i],-3,.8),
                                       ('L_Clavicle',1,3,.28),('R_Clavicle',-1,-3,.28)]:
            def move(f):
                a=(f-TARGET[i])*2*tau/STRIDES[i]-delay
                turn={'Waist':-14.,'Spine02':-18.,'Head':30.}.get(name,0.) if i==0 else 0.
                return pitch+(1.5,1.1,2.1)[i]*sin(2*a),turn+twist*sin(a)
            hunt.edit_bone(arm,name,move)
    import footclock
    footclock.plant(sc)
    sc.frame_end=GUARD
    footclock.level(sc)
    print('PLANTED',flush=True)


def sockets(sc,folder):
    # fit の形状調整と革巻きはそのまま使い、保持姿勢は独自に計算する。
    original=carry.bake
    def bind(sc,bindings):
        people=carry.setup(sc,bindings)
        for actor,(a,staff,arms) in people.items():
            for side,(socket,chain,targets) in arms.items():
                staff['socket_'+side]=[list(row) for row in socket]
                staff['guides_'+side]=[x.name for x in targets]
            wood=next(o for o in staff.children_recursive if o.type=='MESH')
            bpy.context.view_layer.update()
            pts=grip.xyz(wood,staff)
            staff['extent']=[float(np.min(pts[:,0])),float(np.max(pts[:,0]))]
            print('SOCKET',actor,staff['holds'].to_dict(),list(staff['extent']),flush=True)
        import footclock
        footclock.retarget(sc,people)
        arm,staff,_=people[3]
        staff["skin"]=next(s.name for a,g,s,*_ in bindings if a==arm)
    carry.bake=bind
    try:grip.fit(sc,692)
    finally:carry.bake=original
    sc.frame_set(692)


def actors(sc):
    people={}
    for i in (1,2,3):
        arm=sc.objects[f'Armature.{i:03}']
        staff=sc.objects[f'Staff {i}']
        arms={}
        for side in staff['holds'].keys():
            hand=arm.pose.bones[side+'_Hand']
            arms[side]=(Matrix(staff['socket_'+side]),(hand.parent.parent,hand.parent,hand),
                        [sc.objects[n] for n in staff['guides_'+side]])
        people[i]=arm,staff,arms
    return people
