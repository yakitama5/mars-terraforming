"""Scene04。架空の設計者が工房で引いた線から打上げ台へ移る。"""
import bpy,bmesh
import numpy as np
import math,sys,os,json,hashlib,inspect
from pathlib import Path
from mathutils import Vector,Quaternion,Euler,Matrix
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import scene1_v2 as first
import v2_asset_loader as loader
from v4 import s04_workshop as ws,s04_launchpad as pad
from v4.scenes import s04_workshop_to_pad as old
from v4.s02_skies import set_keys
from v4.s02_terrain import smoothstep,map_texture,math_node,noise_texture
from v4.blender_common import create_camera
A=ROOT/"assets"
D=A/"v2_gallery_models/_pipeline_runs/scene04"
PREV=D.parent/"scene03"
BASE=D/"workshop_4.blend"
CACHE=A/"motion_cache/scene04_p4_04_draw.fbx"
Z=Vector((0,0,1))
KEYS=[92,172,256,328,404]
PROPS={"shelf_books_row_4k":"p1_30","bankers_lamp":"p1_24","model_rocket_1":"p1_28","saturn_v":"p1_29",
       "workshop_books":"p1_31","desk_compass_4k":"p1_27","desk_set_squares_4k":"p1_26"}


def empty(name,parent=None):
    o=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(o)
    o.parent=parent
    return o


def accessory(key,*,name,target_height=None,target_length=None,**kw):
    if key in PROPS:
        root=loader.load_v2_asset(PROPS[key],name=name,center_xy=True,ground=True,target_size_m=target_length)
        meshes=[o for o in root.children_recursive if o.type=="MESH"]
    elif key=="model_rocket_2":
        rocket=pad._load_trimmed_saturn_v(None,0.,0.,0.,None)
        root=rocket["root"]
        root.name=name
        meshes=rocket["meshes"]
    elif key in ("workshop_chair","holddown_clamp"):
        root=empty(name)
        if key=="workshop_chair":
            mat=bpy.data.materials["Mat_WS_Walnut"]
            parts=[((0,0,.432),(.42,.46,.065)),((-.20,0,.76),(.05,.44,.32))]
            parts += [((x,y,.21),(.04,.04,.42)) for x in (-.17,.17) for y in (-.18,.18)]
            parts += [((-.20,y,.63),(.045,.04,.45)) for y in (-.18,.18)]
        else:
            mat=pad._make_metal_material("Support iron",(.14,.12,.10))
            parts=[((0,0,1.7),(1.5,1.6,3.4)),((1.,0,3.65),(3.5,1.25,.62))]
        meshes=[ws._add_box(name+str(i),root,pos,size,mat) for i,(pos,size) in enumerate(parts)]
    else:
        file={"drafting_pencil_v3_4k":"s04_drafting_pencil","vintage_mug_4k":"s04_ceramic_mug"}[key]
        root=empty(name)
        imported=loader._import(str(A/"forma_s04"/(file+".glb")))
        for o in imported:
            if not o.parent:
                o.parent=root
        meshes=[o for o in imported if o.type=="MESH"]
    bpy.context.view_layer.update()
    if target_height:
        lo,hi=loader.world_bounds(root)
        root.scale*=target_height/(hi[2]-lo[2])
    bpy.context.view_layer.update()
    # 旧版の本列と鉛筆はルート直下にあることを前提に複製・再整列する。
    for obj in meshes:
        mat=obj.matrix_world.copy()
        obj.parent=root
        obj.matrix_world=mat
    return dict(root=root,meshes=meshes)


def drawing():
    old_objects=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(CACHE))
    imported=set(bpy.data.objects)-old_objects
    rig=next(o for o in imported if o.type=="ARMATURE")
    action=rig.animation_data.action
    samples={}
    for f in range(1,73):
        bpy.context.scene.frame_set(f)
        samples[f]={k:rig.pose.bones[k].matrix_basis.to_quaternion() for k in ("Spine01","Spine02","R_Clavicle","Head")}
    report=dict(rig="p4_04",bones=len(rig.pose.bones),frames=list(action.frame_range),sha256=hashlib.sha256(CACHE.read_bytes()).hexdigest(),
                changes={k:max(q.rotation_difference(samples[1][k]).angle for q in [s[k] for s in samples.values()]) for k in samples[1]})
    (D/"motion_check.json").write_text(json.dumps(report,indent=2))
    print("DRAW",report,flush=True)
    bpy.data.batch_remove(ids=tuple(imported))
    bpy.context.scene.frame_set(1)
    return samples


def architect(ws_root,frames,pose_fn,moon_local_target,**kwargs):
    draw=drawing()
    root=loader.load_v2_asset("p4_04",name="Harbor designer",target_size_m=1.78,ground=True,center_xy=True)
    root.parent=ws_root
    meshes=[m for m in root.children_recursive if m.type=="MESH"]
    arm=next(o for o in root.children_recursive if o.type=="ARMATURE")
    body=max(meshes,key=lambda x:len(x.data.vertices))
    eng=dict(root=root,armature=arm,meshes=meshes)
    arm.animation_data_clear()
    ws._reset_armature_pose(arm)
    ws._normalize_skinned_height(eng,1.78)
    for old_name,new in (("NeckTwist01","Neck"),("Waist","Spine00")):
        if not arm.data.bones.get(new):
            arm.data.bones[old_name].name=new
    for obj in meshes:
        obj.visible_glossy=False
    from scene4_wardrobe import dress
    dress(body,arm,root)
    bones=arm.pose.bones
    left=(bones["L_Thigh"].head-bones["R_Thigh"].head).normalized()
    forward=(bones["L_ToeBase"].head-bones["L_Foot"].head).normalized()
    up=arm.matrix_world.to_3x3().inverted()@Z
    horiz=left.cross(up).normalized()
    if horiz.dot(forward)<0:
        horiz.negate()
    arm["s04_forward_local"]=list(horiz)
    arm["s04_left_local"]=list(left)
    fw=arm.matrix_world.to_3x3()@horiz
    root.rotation_euler.z=math.radians(164)-math.atan2(fw.y,fw.x)
    bpy.context.view_layer.update()
    root.location+=Vector((.64,.44,.58))-(arm.matrix_world@bones["Pelvis"].head)
    origin=root.location.copy()
    print("ARCHITECT",origin,fw,body.name,flush=True)
    poses={}
    for f,mode in [(1,"contemplating"),(100,"contemplating"),(120,"ruler_start"),(140,"pencil_pickup"),
                   (160,"drafting_f15"),(172,"drafting_f15"),(216,"drafting_f15"),(246,"drafting_f16"),
                   (256,"drafting_f16"),(316,"retract_f17"),(432,"retract_f17")]:
        root.location=origin+Vector((.24 if f>=316 else 0.,0.,-.011 if f<=100 else 0.))
        root.keyframe_insert("location",frame=f)
        poses[f]=pose_fn(arm,body,mode=mode,frame=f,moon_target_local=moon_local_target)
    sc=bpy.context.scene
    originals={}
    for f in range(172,261):
        sc.frame_set(f)
        originals[f]={k:bones[k].rotation_quaternion.copy() for k in draw[1]}
    for f,values in originals.items():
        phase=min(72,1+max(0,f-183))
        gain=smoothstep(172,202,f)*(1-smoothstep(246,260,f))
        for k,base in values.items():
            delta=draw[1][k].rotation_difference(draw[phase][k])
            bones[k].rotation_quaternion=base@Quaternion().slerp(delta,gain*(.20 if k=="Head" else .46))
            bones[k].keyframe_insert("rotation_quaternion",frame=f)
    sc.frame_set(1)
    return dict(eng=eng,body=body,armature=arm,expr_info={},shader_info={},p15=poses[172],p16=poses[256])


def workshop():
    # 旧版の工房からセット・接触制御を継承。人物の読込分岐を丸ごと差し替え、
    # 旧版の個人固有の顔・UV・表情・実写参照をロードしない。
    src=inspect.getsource(ws.build_workshop)
    a=src.index("    if char_mode ==")
    b=src.index("    # Align brass ruler",a)
    src=src[:a]+'''    v40_info=architect(ws_root,frames,_pose_engineer_frame,moon_local_target)
    eng=v40_info["eng"]
    arm=eng["armature"]
    mesh_obj=v40_info["body"]
    expr_info=shader_info={}
    p15_info,p16_info=v40_info["p15"],v40_info["p16"]
'''+src[b:]
    a=src.index("        path = tripo_dir / filename")
    b=src.index("        sheet =",a)
    src=src[:a]+src[b:]
    src=src.replace('_make_blueprint_material(previs_root, path)["material"]','_make_orbit_sketch_material() if name!="Instrument" else _make_blueprint_material(previs_root)["material"]')
    src=src.replace('if char_mode == "v40" and arm is not None:',"if arm is not None:")
    src=src.replace("obj.animation_data.action.fcurves","curves_for(obj.animation_data.action)").replace("action.fcurves","curves_for(action)")
    src=src.replace("(-0.68, 0.40, DESK_TOP_Z)","(-0.87, 0.365, DESK_TOP_Z)")
    src=src.replace("safe_near + 4.0 * (safe_far - safe_near)","safe_near - axis_xy*.1582")
    src=src.replace("# F14 rest of the pencil:", """tip15+=Vector((.071,.019,-.00043))
    tip16+=Vector((.071,.019,-.00043))
    rot15=Vector((.535,-.477,.697)).normalized().to_track_quat("Z","Y").to_euler()
    rot16=Vector((.488,-.52,.701)).normalized().to_track_quat("Z","Y").to_euler()
    # F14 rest of the pencil:""")
    src=src.replace("mid.y + normal_xy.y", "mid.y+.019 + normal_xy.y")
    src=src.replace("mid.x + normal_xy.x","mid.x+.071 + normal_xy.x")
    src=src.replace("0.20 * influence","-.035 * influence")
    # p4_04 の指面から求めた線と実際の筆軸を照合。指の谷を軸にして手を回す。
    src=src.replace("right_offset = pencil_obj.matrix_world.inverted() @ calibrated_hand","""shaft=Vector((.601066,-.000415,.799199)).normalized()
        pivot=Vector((.15668,.374895,.775768))
        correction=shaft.rotation_difference(Vector((.535,-.477,.697)).normalized())
        calibrated_hand.translation+=Vector((-.071,-.019,.00043))
        center=calibrated_hand.translation
        calibrated_hand=correction.to_matrix().to_4x4()@calibrated_hand
        calibrated_hand.translation=tip_aim+correction@(center-pivot)
        right_offset=pencil_obj.matrix_world.inverted()@calibrated_hand""")
    src=src.replace("                pole = poles[f].copy()", """                if side=="L":
                    target.translation+=Vector((.065,-.075,-.0054))
                pole = poles[f].copy()""")
    src=src.replace("inst_root.scale = scale_xyz","inst_root.scale = Vector(scale_xyz)*.344")
    src=src.replace("shelf_x + 0.09, r_y","shelf_x + 0.153, r_y")
    src=src.replace("tip16 + Vector((0.0, 0.0, 0.065))","tip16 + Vector((0.0, 0.0, 0.016))")
    src=src.replace("for f in (280, 300):","_key_prop(pencil_obj, 256, tip16 + Vector((0.,0.,.019)), rot16)\n    for f in (280, 300):")
    src=src.replace("0.065, math_node(gnt", ".012, math_node(gnt").replace('g_fres.outputs["Fac"], 0.36','g_fres.outputs["Fac"], .07')
    src=src.replace("(-0.70, 0.62, DESK_TOP_Z)","(-0.60, 0.62, DESK_TOP_Z)")
    ws.F14_RIGHT_ARM.update(finger_curl=.045,palm_roll_deg=3.,wrist_above_paper=.025)
    ws.PENCIL_BARREL_DIAM_M=.009
    env=dict(vars(ws),architect=architect,curves_for=first._fcurves,load_tripo_asset=accessory)
    with patch.object(ws,"load_tripo_asset",accessory),patch.object(ws,"DESK_PROPS",(ws.DESK_PROPS[0],ws.DESK_PROPS[-1])):
        exec(compile(src,"<workshop-v2>","exec"),env)
        return env["build_workshop"](tripo_dir=A/"v2_gallery_models",previs_root=ROOT,
           frames=dict(f14=92,f15=172,f16=256,f17=328,f_end=432))


def close_grip(pencil):
    sc=bpy.context.scene
    eng=sc.objects["Harbor designer"]
    arm=next(o for o in eng.children_recursive if o.type=="ARMATURE")
    body=max((o for o in eng.children_recursive if o.type=="MESH"),key=lambda o:len(o.data.vertices))
    sc.frame_set(172)
    evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    corrections={}
    for key in ("R_Index","R_Mid"):
        group=body.vertex_groups[key+"3"].index
        m=pencil.matrix_world.inverted()@body.matrix_world
        points=[m@v.co for v in evaluated.vertices if any(g.group==group and g.weight>.24 for g in v.groups)]
        source=min(points,key=lambda p:p.xy.length)
        dest=source.copy()
        dest.xy=source.xy.normalized()*(.00445 if key=="R_Index" else .0004)
        pb=arm.pose.bones[key+"1"]
        local=pb.matrix.inverted()@arm.matrix_world.inverted()@pencil.matrix_world
        corrections[pb.name]=(local@source).rotation_difference(local@dest)
    values={}
    for f in range(140,317):
        sc.frame_set(f)
        values[f]={k:arm.pose.bones[k].rotation_quaternion.copy() for k in corrections}
    for f,rots in values.items():
        for k,r in rots.items():
            pb=arm.pose.bones[k]
            weight=smoothstep(140,160,f)*(1.-smoothstep(300,316,f))
            pb.rotation_quaternion=r@Quaternion().slerp(corrections[k],weight)
            pb.keyframe_insert("rotation_quaternion",frame=f)

def stage():
    scene=first.reset_scene()
    first.setup_cycles(scene,32)
    scene.render.fps=24
    scene.frame_end=432
    scene.render.use_motion_blur=True
    scene.view_settings.look="AgX - Medium High Contrast"
    info=workshop()
    close_grip(info["pencil"])
    for obj in info["pencil"].children_recursive:
        if obj.type=="MESH":
            obj.data.materials.clear()
            # 短い削り面以外は木軸。原形状の中央部には芯しか含まれないため全長から外径を採る。
            r=max(v.co.xy.length for v in obj.data.vertices if .02<v.co.z<.145)
            obj.data.transform(Matrix.Diagonal((.0045/r,.0045/r,1.,1.)))
            for label,color in [("Yellow ochre",(.86,.395,.028)),("Cedar",(.84,.58,.315)),("Graphite",(.021,.015,.012)),("Ferrule",(.37,.27,.145)),("Cap",(.33,.047,.012))]:
                mat=ws._make_pbr_solid(label,color,roughness=.33)
                obj.data.materials.append(mat)
            for poly in obj.data.polygons:
                z=poly.center.z
                poly.material_index=2 if z<.0045 else 1 if z<.020 else 0 if z<.161 else 3 if z<.176 else 4
            obj.data.update()
    for obj in info["lights"]:
        factor={"WS_Light_LampFaceKey":.46,"WS_Light_HandRim":.51,"WS_Light_HairRim":.62,
                "WS_Light_SkinSheen":.57,"WS_Light_EyeCatch":.4}.get(obj.name)
        if factor and obj.data.animation_data:
            for fc in first._fcurves(obj.data.animation_data.action):
                if fc.data_path=="energy":
                    for pt in fc.keyframe_points:
                        pt.co.y*=factor
                        pt.handle_left.y*=factor
                        pt.handle_right.y*=factor
    root=info["root"]
    root.rotation_mode="QUATERNION"
    root.rotation_quaternion=Quaternion(Z,-old.MOON_AZIMUTH)
    root.location=old.S03_CAM_LOC-root.rotation_quaternion@Vector((0.,2.35,1.62))
    scene["sheet"]=info["blueprint"].name
    scene["focus"]=info["focus_target"].name if info.get("focus_target") else ""
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE))


def night(scene):
    with bpy.data.libraries.load(str(PREV/"colab_bundle/scene03.blend"),link=False) as (src,dst):
        dst.worlds=src.worlds[:1]
        dst.objects=[n for n in src.objects if n.startswith(("S03_Full","S03_Moon","S03_Ocean"))]
    scene.world=dst.worlds[0]
    objs=list(dst.objects)
    for o in objs:
        scene.collection.objects.link(o)
    scene.frame_set(336)
    # f336 の評価済み状態を保存。波と薄雲だけ時間を進める。
    for o in objs:
        if o.type=="LIGHT":
            o.data.animation_data_clear()
        elif o.type=="MESH":
            for m in o.data.materials:
                m.node_tree.animation_data_clear()
        o.animation_data_clear()
    tree=scene.world.node_tree
    tree.animation_data_clear()
    output=next(n for n in tree.nodes if n.type=="OUTPUT_WORLD")
    orig=output.inputs["Surface"].links[0].from_socket
    # 既存の夜空に発射台の空を結合し、低い夕陽を機体の左へ。
    code=inspect.getsource(old._build_s04_world)
    code=code.replace("tree.nodes.clear()","pass").replace('output = tree.nodes.new("ShaderNodeOutputWorld")','output=existing_output')
    code=code.replace("tree.links.new(night_shader.outputs[\"Shader\"], master_mix.inputs[1])","tree.links.new(night_surface,master_mix.inputs[1])")
    code=code.replace("Vector((0.62, 0.68, 0.38))","Vector((-.335,1.,.031))")
    env=dict(vars(old),existing_output=output,night_surface=orig)
    exec(compile(code,"<s04-night>","exec"),env)
    world=env["_build_s04_world"](scene)
    set_keys(world["dawn_mode"],"default_value",((1,0.),(331,0.),(332,1.)))
    ocean=scene.objects["S03_Ocean_Hero"]
    oc=ocean.modifiers["Ocean"]
    assert abs(oc.time-7.666667)<.00001 and abs(ocean.location.z-240.)<.001
    set_keys(oc,"time",[(f,1.+(f+159)/24.) for f in (0,1,332,432)])
    for fc in first._fcurves(ocean.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation="LINEAR"
    glint=scene.objects["S03_Ocean_MoonGlint"].data
    set_keys(glint,"energy",[(1,glint.energy),(24,glint.energy),(63,.48),(331,.48)])
    cloud=scene.objects["S03_Moon_CirrusVeil"]
    mapping=next(n for n in cloud.active_material.node_tree.nodes if n.type=="MAPPING")
    set_keys(mapping.inputs["Location"],"default_value",[(1,(.20,.04,0.)),(332,(.34,.07,0.))])
    for o in objs:
        set_keys(o,"hide_render",((1,False),(331,False),(332,True)))
    scene.frame_set(1)
    assert abs(oc.time-7.666667)<.00001


def reveal(mat,wire=False):
    if mat.get("front"):
        return
    mat["front"]=True
    nt=mat.node_tree
    surface=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL").inputs["Surface"]
    mix=nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(surface.links[0].from_socket,mix.inputs[1 if wire else 2])
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[2 if wire else 1])
    geo=nt.nodes.new("ShaderNodeNewGeometry")
    sep=nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"],sep.inputs[0])
    front=nt.nodes.new("ShaderNodeValue").outputs[0]
    set_keys(front,"default_value",[(332,145.),(366,139.),(388,112.),(404,87.),(418,38.),(428,12.)])
    noise=noise_texture(nt,geo.outputs["Position"],.58,3.).outputs[0]
    value=math_node(nt,"ADD",math_node(nt,"SUBTRACT",sep.outputs["Z"],front),math_node(nt,"MULTIPLY",noise,4.))
    nt.links.new(map_texture(nt,value,-1.,6.),mix.inputs[0])
    nt.links.new(mix.outputs[0],surface)


def cage(parent):
    data=bpy.data.curves.new("Gold construction lines","CURVE")
    data.dimensions="3D"
    data.bevel_depth=.048
    data.bevel_resolution=1
    def line(coords,loop=False):
        spline=data.splines.new("POLY")
        spline.points.add(len(coords)-1)
        for p,v in zip(spline.points,coords):
            p.co=(*v,1.)
        spline.use_cyclic_u=loop
    stations=[(3.,6.5),(10.,6.6),(22.,6.6),(35.,6.6),(42.,6.6),(50.,6.6),(61.,6.6),(76.,6.6),
              (82.8,4.5),(87.5,4.5),(92.2,3.12),(96.6,2.6),(100.5,2.6),(104.,.6),(110.54,.08)]
    for j in range(12):
        t=math.tau*j/12
        line([(math.cos(t)*r,math.sin(t)*r,z) for z,r in stations])
    for z in sorted([p[0] for p in stations]+[16,28,39,45,56,67,73,79,85,94,102]):
        r=np.interp(z,*zip(*stations))
        line([(math.cos(a)*r,math.sin(a)*r,z) for a in np.arange(64)*math.tau/64],True)
    obj=bpy.data.objects.new("Saturn drafting ribs",data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=parent
    mat=bpy.data.materials.new("Golden tracing")
    mat.use_nodes=True
    nt=mat.node_tree
    emit=nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value=(1.,.36,.045,1.)
    set_keys(emit.inputs["Strength"],"default_value",[(332,.02),(365,4.),(402,4.5),(421,4.),(430,0.)])
    nt.links.new(emit.outputs[0],nt.nodes.get("Material Output").inputs[0])
    data.materials.append(mat)
    reveal(mat,True)
    return obj


def split_stack(rocket):
    root=rocket["root"]
    obj=rocket["meshes"][0]
    parts=[]
    source=bmesh.new()
    source.from_mesh(obj.data)
    for pos,axis in [(42,Z),(82.8,Z),(47.,Z),(76.,Z),(92.2,Z),(96.6,Z),(0.,Vector((1.,0.,0.)))]:
        bmesh.ops.bisect_plane(source,geom=list(source.verts)+list(source.edges)+list(source.faces),
                              plane_co=pos*axis,plane_no=axis,dist=1.e-5)
    for i,(lo,hi) in enumerate([(0,42.),(42.,82.8),(82.8,111.)]):
        stage=empty("Saturn stage "+str(i+1),root)
        set_keys(stage,"location",[(332,(0,0,0)),(410,(0,0,0)),(432,(0,0,4.*i))])
        parts.append(stage)
        for side in (-1,1):
            bm=source.copy()
            def remove(f):
                x,y,z=f.calc_center_median()
                return z<lo-.0001 or z>=hi or (x<0)!=(side<0) or 42.<z<47. or 76.<z<82.8 or 92.2<z<96.6
            bmesh.ops.delete(bm,geom=[f for f in bm.faces if remove(f)],context="FACES")
            mesh=obj.data.copy()
            bm.to_mesh(mesh)
            bm.free()
            half=bpy.data.objects.new(f"Section {i+1} {side}",mesh)
            bpy.context.scene.collection.objects.link(half)
            half.parent=stage
            half.scale=obj.scale
            join=(420,414,396)[i]
            set_keys(half,"location",[(332,(side*4.,0.,0.)),(join-17,(side*2.4,0.,0.)),(join,(0.,0.,0.))])
            for mat in half.data.materials:
                reveal(mat)
        for h in (lo,hi):
            if h<=0 or h>110: continue
            bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=6.32 if h<50 else 4.27,depth=.25)
            cap=bpy.context.object
            cap.parent=stage
            cap.location=(0.,0.,h+(.13 if h==lo else -.13))
            cap.data.materials.append(obj.data.materials[2])
    source.free()
    bpy.data.objects.remove(obj,do_unlink=True)
    cage(root)
    return parts


def equip(key,parent,origin,size,rotation=(0.,0.,0.),body=False):
    part=loader.load_v2_asset("p1_"+key,target_size_m=1.,ground=True,center_xy=True)
    lo,hi=loader.world_bounds(part)
    part.parent=parent
    part.location=origin
    part.rotation_euler=rotation
    part.scale=tuple(np.asarray(part.scale)*np.asarray(size)/(hi-lo))
    if body:
        for mesh in part.children_recursive:
            if mesh.type=="MESH":
                for mat in mesh.data.materials:
                    reveal(mat)
    print("EQUIP",key,(hi-lo).round(3),flush=True)
    return part


def launchpad():
    # 塔は旧版を軸反転。可動アームは独立した実モデルを載せる。
    src=inspect.getsource(pad._build_red_lut_tower)
    src=src.replace("tx = saturn_x - 32.5","tx = saturn_x - 22.")
    src=src.replace("for arm_z, rocket_r in ((36.5, 6.2), (62.5, 5.4), (87.5, 3.8)):","for arm_z, rocket_r in ():")
    env=dict(vars(pad))
    exec(compile(src,"<mobile-tower>","exec"),env)
    with patch.dict(os.environ,S04_LUT="procedural"),patch.object(pad,"load_tripo_asset",accessory),patch.object(pad,"_build_red_lut_tower",env["_build_red_lut_tower"]):
        result=pad.build_coastal_launchpad(tripo_dir=A/"v2_gallery_models")
    tower=empty("Tower mirror",result["root"])
    tower.scale.x=-1.
    tower.location.x=1600.
    for obj in result["lut_objects"]:
        obj.parent=tower
    for index,lamp in enumerate(result["lights"]):
        lamp.location.x=1600.-lamp.location.x
        lamp.rotation_quaternion=(Vector((800.,0.,56.))-lamp.location).to_track_quat("-Z","Y")
    parts=split_stack(result["saturn"])
    equip("02",parts[0],(0.,0.,42.),(13.3,13.3,5.),body=True)
    equip("03",parts[1],(0.,0.,76.),(12.85,12.85,6.8),body=True)
    equip("04",parts[2],(0.,0.,92.2),(5.8,5.8,4.4),body=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=2.38,depth=4.95)
    sleeve=bpy.context.object
    sleeve.parent=parts[2]
    sleeve.location=(0.,0.,94.4)
    sleeve.name="Service module adapter"
    coat=bpy.data.materials.new("Adapter lining")
    coat.use_nodes=True
    coat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.23,.22,.19,1.)
    sleeve.data.materials.append(coat)
    reveal(coat)
    equip("05",parts[0],(-3.,-5.9,21.),(31.,.52,.28),(0.,-math.pi/2,0.),True)
    equip("06",parts[2],(0.,-2.85,94.),(.55,1.14,1.1),body=True)
    origin=empty("Pad hardware",result["root"])
    origin.location=(800.,0.,20.)
    equip("07",origin,(22.,1.,103.),(4.,25.,7.),(0.,0.,math.pi/2))
    for key,z in (("08",88.),("09",63.),("09",36.)):
        arm=empty("Swing arm "+str(z),origin)
        arm.location=(16.,-1.,z)
        equip(key,arm,(-4.4,0.,0.),(2.2,9.4,2.4),(0.,0.,math.pi/2))
        set_keys(arm,"rotation_euler",[(332,(0,0,-.35)),(404,(0,0,-.12)),(432,(0,0,-.86))])
    equip("10",origin,(19.,-14.,-3.),(3.,18.,3.),(0.,0.,math.pi/2))
    equip("11",origin,(15.,-22.,-19.8),(6.,9.,3.5))
    equip("12",origin,(-14.,-10.,-.1),(2.,10.,.72))
    equip("13",origin,(-19.,-12.,0.),(3.,7.,2.5))
    equip("17",origin,(-56.,35.,-20.),(13.,13.,35.))
    return result


def paper(cam,sx,sy):
    info=old._build_camera_blueprint_dissolve_overlay(cam,ROOT,f_switch=332,f_mat_end=421,f_end=432,shift_x=sx,shift_y=sy)
    sheet=info["object"]
    nt=sheet.active_material.node_tree
    nt.animation_data_clear()
    info["progress"].default_value=0.
    mix=next(n for n in nt.nodes if n.type=="MIX_SHADER")
    uv=next(n for n in nt.nodes if n.type=="TEX_COORD").outputs["UV"]
    sep=nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv,sep.inputs[0])
    noise=noise_texture(nt,uv,13.,6.,.71).outputs[0]
    edge=nt.nodes.new("ShaderNodeValue").outputs[0]
    set_keys(edge,"default_value",[(332,1.55),(360,1.46),(383,.93),(404,.44),(421,-.04)])
    dx=math_node(nt,"ABSOLUTE",math_node(nt,"SUBTRACT",sep.outputs[0],.5615),0.)
    offset=math_node(nt,"ADD",math_node(nt,"MULTIPLY",dx,.32),math_node(nt,"MULTIPLY",noise,.115))
    high=math_node(nt,"ADD",sep.outputs[1],offset)
    factor=map_texture(nt,math_node(nt,"SUBTRACT",edge,high),-.019,.025)
    nt.links.new(factor,mix.inputs[0])
    emission=nt.nodes["OV_EMIT"]
    strength=nt.nodes.new("ShaderNodeValue").outputs[0]
    set_keys(strength,"default_value",[(332,0.),(338,0.),(356,.83),(377,.48),(404,.00),(421,0.)])
    zone=math_node(nt,"MULTIPLY",map_texture(nt,dx,.035,.014),map_texture(nt,sep.outputs[1],.13,.2))
    original=emission.inputs["Color"].links[0].from_socket
    fade=nt.nodes.new("ShaderNodeValue").outputs[0]
    set_keys(fade,"default_value",[(332,0.),(352,0.),(393,1.)])
    clear=math_node(nt,"MULTIPLY",fade,map_texture(nt,dx,.07,.19))
    original=old.mix_colors(nt,"MIX",clear,original,(.7,.59,.42,1.))
    value=nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(original,value.inputs[0])
    ink=map_texture(nt,value.outputs[0],.36,.045)
    glow=math_node(nt,"MULTIPLY",strength,math_node(nt,"MULTIPLY",ink,zone))
    nt.links.new(old.mix_colors(nt,"ADD",glow,original,(2.3,1.38,.38,1.)),emission.inputs["Color"])
    return sheet


def animate(sc):
    root=sc.objects["Workshop_Root"]
    bp=sc.objects[sc["sheet"]]
    before=json.loads((PREV/"end_state.json").read_text())
    cam=create_camera("Workshop lens",lens=43.5,clip_start=.03,clip_end=25000.)
    sc.camera=cam
    cam.rotation_mode="QUATERNION"
    cam.data.sensor_width=36.
    cam.data.dof.use_dof=True
    set_keys(cam.data.dof,"focus_distance",[(0,480.),(1,480.),(30,30.),(58,2.8),(92,1.24),(172,1.08),(256,1.),(324,1.389),(331,1.389),(332,200.)])
    set_keys(cam.data.dof,"aperture_fstop",[(0,128.),(1,128.),(54,26.),(92,8.),(172,6.),(256,6.),(288,16.)])
    set_keys(cam.data.dof,"use_dof",[(1,True),(288,True),(289,False)])
    set_keys(sc.render,"motion_blur_shutter",[(0,.04),(1,.04),(92,.06),(330,.06),(331,.001),(333,.001),(334,.04),(432,.04)])
    sc.frame_set(1)
    mat=root.matrix_world.copy()
    def target(p,t,l):
        a=mat@Vector(p)
        return a,((mat@Vector(t))-a).to_track_quat("-Z","Y"),l
    p17=bp.matrix_world.translation+Z*(50./36.)
    last=(p17,root.rotation_quaternion@Quaternion(Z,old.BP_YAW),36.*(p17.z-bp.matrix_world.translation.z))
    shots=[(1,(Vector([r[3] for r in before["camera_world"]][:3]),Quaternion(before["camera_quaternion_wxyz"]),43.5)),
           (92,target((-.02,-.97,1.26),(.025,1.55,1.035),26.)),
           (172,target((-.065,-.588,1.41),(.085,.71,.97),29.)),
           (256,target((.319,.378,2.028),(.057,.633,.804),33.)),(324,last)]
    distance=110.54/(.5625*(old.BP_ROCKET_BOT_Y_NORM-old.BP_ROCKET_TIP_Y_NORM))
    sx0=.5-old.BP_ROCKET_AXIS_X_NORM
    sy0=(75.27-39.)/distance-(.5-(old.BP_ROCKET_TIP_Y_NORM+old.BP_ROCKET_BOT_Y_NORM)/2)*.5625
    ov=paper(cam,sx0,sy0)
    previous=shots[0][1][1]
    for f in range(433):
        sx=sy=0.
        if f==0:
            ref=before["previous"]
            p,q,l=Matrix(ref["camera_world"]).translation,Quaternion(ref["camera_quaternion_wxyz"]),ref["lens_mm"]
        elif f<332:
            p,q,l=last
            for (a,(pa,qa,la)),(b,(pb,qb,lb)) in zip(shots,shots[1:]):
                if a<=f<=b:
                    u=smoothstep(a,b,f)
                    v=smoothstep(13,b,f) if a==1 else u
                    p=pa.lerp(pb,u)
                    q=qa.slerp(qb,v)
                    l=la+(lb-la)*v
                    if a==172:
                        p+=root.rotation_quaternion@Vector((.08,-.95,.35))*(.14*math.sin(math.pi*u))
                    if a==256:
                        p+=Z*(.12*math.sin(math.pi*u))
                    break
        else:
            u=smoothstep(337,404,f)
            t=max(0,(f-404)/28.)
            retreat=t*t*(1.58-.58*t)
            dist=distance+(192.7-distance)*u+63.3*retreat
            alt=39.+76.*u-30.*retreat
            yaw=math.radians(4.2*u+1.3*retreat)
            ray=Vector((math.sin(yaw),math.cos(yaw),0.))
            p=Vector((800.,0.,alt))-dist*ray
            q=ray.to_track_quat("-Z","Y")@Quaternion(Z,math.radians(.36)*math.sin(math.pi*u)**2)
            sx=sx0*(1-u)
            sy=sy0+(-.223-sy0)*u+.177*retreat
            l=36.
            # 正面を向く投影平面上で実機と紙の先端・下端を重ねる。
            scale=distance/dist
            roll=-math.radians(.36)*math.sin(math.pi*u)**2
            ov.rotation_euler.z=roll
            ov.scale=(scale,scale,1.)
            ov.location=Quaternion(Z,roll)@Vector((1.2*sx0*scale,1.2*(20.-alt)/dist+.675*scale*(old.BP_ROCKET_BOT_Y_NORM-.5),-1.2))
            for prop in ("location","scale","rotation_euler"):
                ov.keyframe_insert(prop,frame=f)
        q.make_compatible(previous)
        previous=q.copy()
        cam.location=p
        cam.rotation_quaternion=q
        cam.data.lens=l
        cam.data.shift_x=sx
        cam.data.shift_y=sy
        for key in ["location","rotation_quaternion"]:
            cam.keyframe_insert(key,frame=f)
        for key in ["lens","shift_x","shift_y"]:
            cam.data.keyframe_insert(key,frame=f)
    for bag in [cam.animation_data.action,cam.data.animation_data.action]:
        for fc in first._fcurves(bag):
            for k in fc.keyframe_points:
                if k.co.x==331:
                    k.interpolation="CONSTANT"
    audit={}
    for f in [0,1,92,172,256,328,331,332,404,431,432]:
        sc.frame_set(f)
        row=dict(camera=[list(r) for r in cam.matrix_world],lens=cam.data.lens,shift=[cam.data.shift_x,cam.data.shift_y],
                 moon=list(sc.objects["S03_Full_Moon"].matrix_world.translation),
                 wave=sc.objects["S03_Ocean_Hero"].modifiers["Ocean"].time)
        if f in (328,331,332,404):
            if f<332:
                pts=[bp.matrix_world@Vector((old.BP_ROCKET_AXIS_X_NORM-.5,(.5-y)*.5625,0.)) for y in (old.BP_ROCKET_TIP_Y_NORM,old.BP_ROCKET_BOT_Y_NORM)]
            else:
                pts=[Vector((800.,0.,z)) for z in [130.54,20.]]
            row["axis"]=[[xy.x*1920,(1.-xy.y)*1080] for xy in [old.world_to_camera_view(sc,cam,x) for x in pts]]
            if f>=332:
                paper_pts=[ov.matrix_world@Vector((1.2*(old.BP_ROCKET_AXIS_X_NORM-.5),.675*(.5-y),0.)) for y in (old.BP_ROCKET_TIP_Y_NORM,old.BP_ROCKET_BOT_Y_NORM)]
                row["overlay"]=[[xy.x*1920,(1.-xy.y)*1080] for xy in [old.world_to_camera_view(sc,cam,x) for x in paper_pts]]
                row["delta_px_960"]=(np.linalg.norm(np.subtract(row["axis"],row["overlay"]),axis=1)*.5).tolist()
                assert max(row["delta_px_960"])<3.,row
        audit[f]=row
    error=np.linalg.norm(np.subtract(audit[332]["axis"],audit[328]["axis"]),axis=1)
    print("AXIS",error,audit[328]["axis"],audit[332]["axis"],flush=True)
    audit["px_delta"]=error.tolist()
    audit["camera_delta"]=float(np.max(np.abs(np.subtract(audit[1]["camera"],before["camera_world"]))))
    (D/"entry_check.json").write_text(json.dumps(audit,indent=2))
    sc.frame_set(1)


def finish():
    sc=bpy.context.scene
    pad_root=sc.objects["Launchpad_Root"]
    hardware=set(pad_root.children_recursive)
    for o in list(sc.objects):
        if o in hardware or o.name.startswith("Pad_Sun_"):
            set_keys(o,"hide_render",[(1,True),(331,True),(332,False)])
        elif o.type in ("MESH","CURVE","LIGHT") and not o.name.startswith("S03_") and not o.hide_render:
            set_keys(o,"hide_render",[(1,False),(331,False),(332,True)])
    animate(sc)
    sc.render.use_persistent_data=False
    bpy.ops.wm.save_as_mainfile(filepath=str(D/"keys_iter_4.blend"))


def contact():
    # 鉛筆の軸に最も近い指腹の三角形から、指の付け根の回転だけを補正する。
    from mathutils.bvhtree import BVHTree
    sc=bpy.context.scene
    pencil=sc.objects["WS_Tripo_Pencil4K"]
    tip=next(o for o in pencil.children_recursive if o.type=="MESH")
    tip.data.transform(Matrix.Translation((0.,0.,.000321)))
    eng=sc.objects["Harbor designer"]
    arm=next(o for o in eng.children_recursive if o.type=="ARMATURE")
    body=max((o for o in eng.children_recursive if o.type=="MESH"),key=lambda o:len(o.data.vertices))
    sc.frame_set(172)
    evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    matrix=pencil.matrix_world.inverted()@body.matrix_world
    points=[matrix@v.co for v in evaluated.vertices]
    for name,radius in [("R_Mid",.00538)]:
        group=body.vertex_groups[name+"3"].index
        verts={v.index for v in evaluated.vertices if any(g.group==group and g.weight>.24 for g in v.groups)}
        faces=[list(t.vertices) for t in evaluated.loop_triangles if set(t.vertices).issubset(verts)]
        tree=BVHTree.FromPolygons(points,faces)
        point,_,_,distance=min([tree.find_nearest(Vector((0.,0.,j*.0001))) for j in range(180,580)],key=lambda hit:hit[3])
        desired=point.copy()
        desired.xy=point.xy.normalized()*radius
        pb=arm.pose.bones[name+"1"]
        local=pb.matrix.inverted()@arm.matrix_world.inverted()@pencil.matrix_world
        delta=(local@point).rotation_difference(local@desired)
        print("grip",name,point[:],desired[:],distance)
        curves=sorted([fc for fc in first._fcurves(arm.animation_data.action) if fc.data_path==pb.path_from_id("rotation_quaternion")],key=lambda fc:fc.array_index)
        for pts in zip(*[fc.keyframe_points for fc in curves]):
            f=pts[0].co.x
            if 140<f<316:
                w=smoothstep(140,160,f)*(1.-smoothstep(300,316,f))
                q=Quaternion([p.co.y for p in pts])@Quaternion().slerp(delta,w)
                for pt,val in zip(pts,q):
                    pt.co.y=val
        for fc in curves: fc.update()
    sc.frame_set(1)

if __name__=="__main__":
    if not BASE.exists():
        stage()
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    contact()
    night(bpy.context.scene)
    launchpad()
    finish()
