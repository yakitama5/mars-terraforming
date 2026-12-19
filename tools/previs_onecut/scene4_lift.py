"""第4回。握りの局所行列を不変に保ち、前腕のねじりを平行移動で制御。"""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector,Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene4_reach import compose,between,set_tool,normalize,D,smoothstep,Z,ws

Y=Vector((0.,1.,0.))

def solve(sc):
    ob=sc.objects
    world=ob["Workshop_Root"].matrix_world.copy()
    arm=next(o for o in ob["Harbor designer"].children_recursive if o.type=="ARMATURE")
    pen=ob["WS_Tripo_Pencil4K"]
    bones=arm.pose.bones
    upper,lower,hand="R_Upperarm","R_Forearm","R_Hand"
    def matrix(k):
        return world.inverted()@arm.matrix_world@bones[k].matrix
    sc.frame_set(100)
    start=matrix(hand)
    previous={k:matrix(k).to_quaternion() for k in (upper,lower)}
    first_elbow=matrix(lower).translation.copy()
    sc.frame_set(172)
    grip=pen.matrix_local.inverted()@matrix(hand)
    to_thumb=matrix("R_Thumb1").inverted()@pen.matrix_local
    spread=(to_thumb@Vector((.00222,-.00393,.05895))).rotation_difference(to_thumb@Vector((.0026,-.00463,.05895)))
    thumb={}
    for f in range(120,333):
        sc.frame_set(f)
        thumb[f]=bones["R_Thumb1"].rotation_quaternion.copy()
    ob["WS_Desk_Books"].location.y=.855
    sc.frame_set(140)
    pick=pen.matrix_local.copy()
    pick=compose(Vector((.358,.935,.8649)),Quaternion(Z,-.83)@pick.to_quaternion())
    axis=pick.to_quaternion()@Z
    targets={}
    for f in range(160,333):
        sc.frame_set(f)
        mat=pen.matrix_local
        yaw=.82-.18*smoothstep(274,298,f)
        margin=.0065*(1.-smoothstep(247,257,f))
        targets[f]=compose(mat.translation-margin*Vector((.357,.934,0.)),Quaternion(Z,yaw)@mat.to_quaternion())
    pen.animation_data_clear()
    for f in range(1,333):
        tool=pick if f<=140 else targets.get(f)
        if tool is None:
            u=smoothstep(140,160,f)
            tool=between(pick,targets[160],u,.067*math.sin(math.pi*u))
            tool.translation.x-=.116*math.sin(math.pi*u)
        if f>=140 or f==1:set_tool(pen,tool,f)
        if f<=100:continue
        sc.frame_set(f)
        target=tool@grip
        if f<140:
            near=target.copy()
            near.translation-=.082*axis
            a=smoothstep(100,128,f)
            target=between(start,near,a,.082*math.sin(math.pi*a))
            target.translation+=.082*axis*smoothstep(128,140,f)
        if f in thumb:
            weight=smoothstep(120,130,f)*(1.-.50*smoothstep(150,160,f))
            bones["R_Thumb1"].rotation_quaternion=thumb[f]@Quaternion().slerp(spread,weight)
            bones["R_Thumb1"].keyframe_insert("rotation_quaternion",frame=f)
        wrist=target.translation
        # 肘が肋骨の外側に残り、前腕の先に手が来るよう曲げ平面を選ぶ。
        hint=wrist-(target.to_quaternion()@Y)*.224+Vector((.008,.052,-.067))
        pole=first_elbow.lerp(hint,smoothstep(100,125,f))
        ws._solve_2bone_ik_world(arm,upper,lower,hand,world@wrist,world@pole)
        bpy.context.view_layer.update()
        for key in (upper,lower):
            # 骨の向きだけを前フレームから運び、IKに残る軸回転を取り除く。
            current=matrix(key).to_quaternion()
            q=previous[key]
            aim=(q@Y).rotation_difference(current@Y)@q
            delta=world.to_quaternion()@aim@current.inverted()@world.to_quaternion().inverted()
            if key==upper:
                keep=matrix(lower).to_quaternion()
                ws._world_delta_bone(arm,key,delta)
                back=world.to_quaternion()@keep@matrix(lower).to_quaternion().inverted()@world.to_quaternion().inverted()
                ws._world_delta_bone(arm,lower,back)
            else:
                ws._world_delta_bone(arm,key,delta)
            previous[key]=aim.normalized()
        ws._world_delta_bone(arm,hand,(world@target).to_quaternion()@(arm.matrix_world@bones[hand].matrix).to_quaternion().inverted())
        for key in (upper,lower,hand):
            bones[key].keyframe_insert("rotation_quaternion",frame=f)
    normalize(pen)
    normalize(arm)
    sc.frame_set(1)

if __name__=="__main__":
    solve(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(D/"motion_iter_4.blend"))
