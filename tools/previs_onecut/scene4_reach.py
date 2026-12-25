"""第2回の道具の持ち替え。原画と試写に共通のリグへ焼き込む。"""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scene4_v2 as main
from scene4_v2 import ws,smoothstep,Z,D,first

def compose(p,q):
    return Matrix.Translation(p)@q.to_matrix().to_4x4()

def between(a,b,u,lift=0.):
    return compose(a.translation.lerp(b.translation,u)+Z*lift,a.to_quaternion().slerp(b.to_quaternion(),u))

def set_tool(o,mat,f):
    o.location=mat.translation
    o.rotation_mode="QUATERNION"
    o.rotation_quaternion=mat.to_quaternion()
    for prop in ("location","rotation_quaternion"):
        o.keyframe_insert(prop,frame=f)

def rebuild(sc):
    ob=sc.objects
    root=ob["Workshop_Root"]
    eng=ob["Harbor designer"]
    arm=next(o for o in eng.children_recursive if o.type=="ARMATURE")
    body=max((o for o in eng.children_recursive if o.type=="MESH"),key=lambda o:len(o.data.vertices))
    bones=arm.pose.bones
    pen=ob["WS_Tripo_Pencil4K"]
    rule=ob["WS_Forma_BrassRuler"]
    books=ob["WS_Desk_Books"]
    books.location.y=.959
    books.location.x=.479
    books.scale.y*=.655
    # 残っていた旧上衣の内側の面をレンダーから除外。新しい袖のみを表示。
    old=next(m for m in body.data.materials if m.name=="Ivory oxford")
    clear=bpy.data.materials.new("Retired underlayer")
    clear.use_nodes=True
    nt=clear.node_tree
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0],nt.nodes.get("Material Output").inputs[0])
    body.data.materials[body.data.materials.find(old.name)]=clear
    local=root.matrix_world.inverted()
    def m(k):return local@arm.matrix_world@bones[k].matrix
    fingers=[b.name for b in bones if b.name[2:].startswith(("Index","Thumb","Pinky","Ring","Mid"))]
    keys=fingers+[s+k for s in ("R_","L_") for k in ("Upperarm","Forearm","Hand")]
    original={}
    for f in range(100,317):
        sc.frame_set(f)
        original[f]={"pen":pen.matrix_local.copy(),"rule":rule.matrix_local.copy(),
                     **{s+k:m(s+k) for s in ("R_","L_") for k in ("Hand","Forearm")},
                     "angles":{k:bones[k].rotation_quaternion.copy() for k in keys},
                     "scales":{k:bones[k].scale.copy() for k in keys}}
    pick=compose(Vector((.336,.914,.8636)),Vector((1.,0.,0.)).to_track_quat("Z","Y")@Quaternion(Z,.35))
    sc.frame_set(172)
    to_index=(arm.matrix_world@bones["R_Index1"].matrix).inverted()@pen.matrix_world
    release=(to_index@Vector((-.0042,-.00146,.0281))).rotation_difference(to_index@Vector((-.0063,-.0022,.0281)))
    hold=original[172]["pen"].inverted()@original[172]["R_Hand"]
    start=original[100]
    grip=pick@hold
    landing=original[160]["pen"]
    for obj in (pen,rule):
        obj.animation_data_clear()
    pa=Vector((.33973,.35184,.78918))
    resting=original[172]["L_Hand"]
    angle=Quaternion((1.,0.,0.),-.225)
    corrected=compose(pa+Z*.00165+angle@(resting.translation-pa),angle@resting.to_quaternion())
    rule0=original[172]["rule"]
    ref=rule0.inverted()@pa
    def press(f):
        current=original[f]["rule"]
        a=current@ref
        turn=Quaternion(Z,.125*(current.to_quaternion()@rule0.to_quaternion().inverted()).to_euler().z)
        return compose(a+Z*.00165+turn@(corrected.translation-pa-Z*.00165),turn@corrected.to_quaternion())
    for f in range(1,433):
        if f<=140:
            tool=pick.copy()
        elif f<160:
            u=smoothstep(140,160,f)
            tool=between(pick,landing,u,.077*math.sin(math.pi*u))
        else:tool=original[min(316,f)]["pen"].copy()
        if f<=316:
            set_tool(pen,tool,f)
        ruler=original[max(100,min(316,f))]["rule"]
        if 100<=f<=316 or f in (1,432):set_tool(rule,ruler,f)
    for obj in (pen,rule):
        normalize(obj)
    world=root.matrix_world.copy()
    for side in ("R_","L_"):
        upper,lower,hand=[side+k for k in ("Upperarm","Forearm","Hand")]
        for f in range(101,160 if side=="R_" else 316):
            sc.frame_set(f)
            if side=="R_":
                u=smoothstep(100,140,f)
                if f<=140:
                    near=grip.copy()
                    near.translation.x-=.082
                    a=smoothstep(100,128,f)
                    target=between(start[hand],near,a,.082*math.sin(math.pi*a))
                    target.translation.x+=.082*smoothstep(128,140,f)

                else:target=pen.matrix_local@hold
                pole=start[lower].translation.lerp(original[160][lower].translation,smoothstep(122,160,f))
                pole+=Vector((.11,.14,0.))*(math.sin(math.pi*u) if f<140 else 0.)
                pole.y+=.13*smoothstep(100,140,f)*(1.-smoothstep(140,160,f))
                lo,hi=100,172
                mix=smoothstep(101,123,f)
                arm_bend=smoothstep(100,160,f)
                arm_start,arm_end=100,160
            else:
                if f<120:
                    u=smoothstep(100,120,f)
                    target=between(start[hand],press(120),u,.054*math.sin(math.pi*u))
                    target.translation.x-=.138*math.sin(math.pi*u)
                    pole=start[lower].translation.lerp(original[120][lower].translation,u)
                    pole+=Vector((-.055,-.275,-.01))*math.sin(math.pi*u)
                    lo,hi,mix=100,172,smoothstep(100,116,f)
                    arm_start,arm_end,arm_bend=100,120,u
                elif f<=300:
                    target=press(f)
                    pole=original[f][lower].translation
                    lo,hi,mix=172,172,0.
                    arm_start,arm_end,arm_bend=f,f,0.
                else:
                    u=smoothstep(300,316,f)
                    target=between(press(300),original[316][hand],u,.067*math.sin(math.pi*u))
                    pole=original[300][lower].translation.lerp(original[316][lower].translation,u)
                    lo,hi,mix=172,316,smoothstep(304,316,f)
                    arm_start,arm_end,arm_bend=300,316,u
            for k in (upper,lower):
                bones[k].rotation_quaternion=original[arm_start]["angles"][k].slerp(original[arm_end]["angles"][k],arm_bend)
            for k in fingers:
                if not k.startswith(side):continue
                bones[k].rotation_quaternion=original[lo]["angles"][k].slerp(original[hi]["angles"][k],mix)
                bones[k].scale=original[lo]["scales"][k].lerp(original[hi]["scales"][k],mix)
            if side=="R_" and f<=140:
                bones["R_Index1"].rotation_quaternion=bones["R_Index1"].rotation_quaternion@Quaternion().slerp(release,smoothstep(121,130,f)*(1.-smoothstep(137,140,f)))
            ws._solve_2bone_ik_world(arm,upper,lower,hand,world@target.translation,world@pole)
            bpy.context.view_layer.update()
            current=(arm.matrix_world@bones[hand].matrix).to_quaternion()
            ws._world_delta_bone(arm,hand,(world@target).to_quaternion()@current.inverted())
            for k in keys:
                if k.startswith(side):
                    bones[k].keyframe_insert("rotation_quaternion",frame=f)
                    if k in fingers:bones[k].keyframe_insert("scale",frame=f)
    for f in range(300,333):
        sc.frame_set(f)
        if f>316:
            goal=world@pen.matrix_local@hold
            ws._solve_2bone_ik_world(arm,"R_Upperarm","R_Forearm","R_Hand",goal.translation,world@original[316]["R_Forearm"].translation)
            bpy.context.view_layer.update()
            current=(arm.matrix_world@bones["R_Hand"].matrix).to_quaternion()
            ws._world_delta_bone(arm,"R_Hand",goal.to_quaternion()@current.inverted())
            for k in ("R_Upperarm","R_Forearm","R_Hand"):bones[k].keyframe_insert("rotation_quaternion",frame=f)
        for k in fingers:
            if k.startswith("R_"):
                bones[k].rotation_quaternion=original[172]["angles"][k]
                bones[k].scale=original[172]["scales"][k]
                for prop in ("rotation_quaternion","scale"):bones[k].keyframe_insert(prop,frame=f)
    normalize(arm)
    sc.frame_set(1)

def normalize(obj):
    paths={}
    for fc in first._fcurves(obj.animation_data.action):
        if fc.data_path.endswith("rotation_quaternion"):
            paths.setdefault(fc.data_path,{})[fc.array_index]=fc
    for name,grp in paths.items():
        if len(grp)!=4:continue
        prev=None
        for pts in zip(*(grp[i].keyframe_points for i in range(4))):
            q=Quaternion([p.co.y for p in pts])
            if prev and q.dot(prev)<0:
                q.negate()
                for p in pts:
                    p.co.y*=-1
                    p.handle_left.y*=-1
                    p.handle_right.y*=-1
            prev=q
        for fc in grp.values():fc.update()

def tabletop(sc):
    # 袖の布の圧縮を机の座標で評価。手や道具には適用しない。
    nt=bpy.data.node_groups.new("Desk cloth contact","GeometryNodeTree")
    nt.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    nt.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    def node(name,*params,op=None):
        n=nt.nodes.new(name)
        if op:n.operation=op
        for socket,value in zip(n.inputs,params):
            if isinstance(value,bpy.types.NodeSocket):nt.links.new(value,socket)
            else:socket.default_value=value
        return n
    def calc(op,a,b):
        return node("ShaderNodeMath",a,b,op=op).outputs[0]
    root=node("GeometryNodeObjectInfo",sc.objects["Workshop_Root"])
    root.transform_space="RELATIVE"
    mat=root.outputs["Transform"]
    inv=node("FunctionNodeInvertMatrix",mat).outputs[0]
    pos=node("GeometryNodeInputPosition").outputs[0]
    local=node("FunctionNodeTransformPoint",pos,inv).outputs[0]
    x,y,z=node("ShaderNodeSeparateXYZ",local).outputs
    floor=calc("SUBTRACT",.7813,calc("MULTIPLY",2.,calc("MAXIMUM",calc("SUBTRACT",x,.537),0.)))
    corrected=node("ShaderNodeCombineXYZ",x,y,calc("MAXIMUM",floor,z)).outputs[0]
    out=node("FunctionNodeTransformPoint",corrected,mat).outputs[0]
    surface=node("GeometryNodeSetPosition",node("NodeGroupInput").outputs[0],True,out)
    node("NodeGroupOutput",surface.outputs[0])
    for key in ("L_Rolled sleeve","R_Rolled sleeve"):
        sc.objects[key].modifiers.new("Desk contact","NODES").node_group=nt

def camera(sc):
    cam=sc.camera
    prior=[]
    for f in range(173,256):
        sc.frame_set(f)
        prior.append((f,cam.rotation_quaternion.copy()))
    for f,q in prior:
        u=smoothstep(172,220,f)*(1.-smoothstep(224,256,f))
        cam.rotation_quaternion=q@Quaternion((1.,0.,0.),-.111*u)
        cam.keyframe_insert("rotation_quaternion",frame=f)
    for arm in [o for o in sc.objects if o.name.startswith("Swing arm ")]:
        # 機体へ向けたまま塔側へ寄せ、開いた外板と交差しないようにする。
        arm.location.x=19.85 if arm.name.startswith("Swing arm 36") else 19.78
    sc.frame_set(1)

if __name__=="__main__":
    sc=bpy.context.scene
    rebuild(sc)
    tabletop(sc)
    camera(sc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(D/"motion_iter_2.blend"))
