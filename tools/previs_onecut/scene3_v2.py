"""Scene03。直前の走行を延長し、夕景、満月、月明かりの海を一台のカメラで継ぐ。"""
from pathlib import Path
import json
import sys
from unittest.mock import patch
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import scene2_v2 as previous
from v4.scenes import s03_hunt_moon_sea as old
from v4 import s03_moon_ocean as water
from v4.s02_skies import set_keys,render_window
from v4.s02_terrain import smoothstep

OUT=previous.OUT.parent/"scene03"
KEYS=(1,76,184,316,336)
BASE=OUT/"savanna_raised.blend"
AZ=math.radians(106)
F=old._bearing_vec(AZ,0)
O=Vector((-25.3525,16.5572,240))+18*F
Z=Vector((0,0,1))
HANDOFF=json.loads((previous.OUT/"end_state.json").read_text())


def seed():
    original=previous.carry
    def carry(arm, pose, forward, axis, cycle, frame, clearance, lift):
        if pose[3]!="L" or frame<=636:
            return original(arm,pose,forward,axis,cycle,frame,clearance,lift)
        target=forward+Z.cross(forward)*.24
        target.z+=.29+.32*smoothstep(636,699,frame)+.042*math.sin(math.tau*cycle/60)
        previous.BASE_CARRY(arm,pose,forward,target.normalized(),cycle,frame,
                            clearance+.035,lift*.09)
    with patch.object(previous,"carry",carry):
        scene,_=previous.build_scene(extend_frames=160)
    old._shift_all_actions(-635)
    old._offset_grass_clock(635)
    scene.frame_start=1
    scene.frame_end=336
    scene.frame_set(1)
    scene["s03_shift"]=-635
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE))


def moon_surface(obj):
    nt=obj.active_material.node_tree
    # 正面写真の円内をローカルXYに投影。球と一緒に追従し、地形が滑らない。
    uv=nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    xy=old.vector_node(nt,"MULTIPLY",uv,(.778,.778,0.))
    mapped=old.vector_node(nt,"ADD",xy,(.141,.108,0.))
    image=nt.nodes.new("ShaderNodeTexImage")
    image.image=bpy.data.images.load(str(ROOT/"assets/planets/moon.jpg"),check_existing=True)
    image.interpolation="Cubic"
    nt.links.new(mapped,image.inputs["Vector"])
    luma=next(n for n in nt.nodes if n.type=="RGBTOBW")
    gamma=next(n for n in nt.nodes if n.type=="GAMMA")
    for node in [luma,gamma]:
        nt.links.new(image.outputs[0],node.inputs["Color"])
    stretch=luma.outputs[0].links[0].to_node
    stretch.inputs["From Min"].default_value=.17
    stretch.inputs["From Max"].default_value=.705
    obj.rotation_mode="QUATERNION"


def dusk_fill():
    # 走者にリンクした面光。上手前から顔、肩、牙と足元を起こす。
    center=previous.track(711)[0]-5.0
    key=old.add_light("S03_Softbox","AREA",previous.shot._camera_position(center+4.,-8.,6.),
                      0.,(1.,.82,.64),target=previous.shot._camera_position(center,0,1.3),size=11.)
    key.light_linking.receiver_collection=bpy.data.collections["Mammoth and hunters • light receivers"]
    set_keys(key.data,"energy",((1,0.),(38,560.),(68,1600.),(80,1750.),(115,840.),(147,0.)))
    rim=bpy.data.objects["S03_Dusk_RakingGold"]
    set_keys(rim.data,"energy",((34,.27),(62,.39),(76,.43)))
    for lamp in bpy.data.objects:
        if lamp.type=="LIGHT" and lamp.light_linking.receiver_collection and lamp.light_linking.receiver_collection.name.startswith("Seed heads"):
            if lamp.name.startswith("Grass"):
                set_keys(lamp.data,"energy",((62,1.62),(76,1.26),(118,.29)))
                set_keys(lamp.data,"color",((76,(1.,.63,.33)),))
            else:
                set_keys(lamp.data,"energy",((62,.15),(76,.09),(118,.02)))
    cool=old.add_light("S03_PathFill","AREA",previous.shot._camera_position(center,-3.,5.),
                       0.,(.50,.68,1.),target=previous.shot._camera_position(center,-1.,0.),size=15.)
    cool.data.use_shadow=False
    set_keys(cool.data,"energy",((1,0.),(42,160.),(76,355.),(118,92.),(148,0.)))
    dust=bpy.data.objects["Dust • warm light below the runners"]
    set_keys(dust.data,"energy",((62,3.32),(76,2.54),(118,.64)))


def graze():
    # 走路の草の高さと横幅を滑らかに減らす。冒頭は前作の寸法を引き継ぐ。
    tr=previous.terrain
    for group in bpy.data.node_groups:
        if group.type!="GEOMETRY" or not any(n.bl_idname=="GeometryNodeInputNamedAttribute" and n.inputs["Name"].default_value=="tuft_size" for n in group.nodes):
            continue
        inst=next(n for n in group.nodes if n.bl_idname=="GeometryNodeInstanceOnPoints")
        target=inst.inputs["Scale"]
        source=target.links[0].from_socket
        pos=group.nodes.new("GeometryNodeInputPosition").outputs["Position"]
        side=old.vector_node(group,"DOT_PRODUCT",pos,tr.direction(*tr.track(0,1),0))
        factor=old.math_node(group,"MULTIPLY",old.map_texture(group,side,-10.,-6.),old.map_texture(group,side,4.,.5))
        strength=group.nodes.new("ShaderNodeValue").outputs[0]
        set_keys(strength,"default_value",((1,0.),(28,.09),(65,.31),(96,.34)))
        scale=old.math_node(group,"SUBTRACT",1.,old.math_node(group,"MULTIPLY",strength,factor))
        group.links.new(old.vector_node(group,"SCALE",source,scale),target)
        print("GRAZE",group.name,flush=True)


def clear_halo(halo):
    nt=halo.active_material.node_tree
    geo=nt.nodes.new("ShaderNodeNewGeometry")
    dot=old.vector_node(nt,"DOT_PRODUCT",geo.outputs["Normal"],geo.outputs["Incoming"])
    radial=old.math_node(nt,"SUBTRACT",1.,old.math_node(nt,"MULTIPLY",dot,dot))
    radius=old.math_node(nt,"MULTIPLY",1.2,old.math_node(nt,"SQRT",radial,0.))
    alpha=next(n for n in nt.nodes if n.type=="MIX_SHADER").inputs[0]
    weight=old.map_texture(nt,radius,.96,1.02,"SMOOTHSTEP")
    weight=old.math_node(nt,"ADD",.13,old.math_node(nt,"MULTIPLY",.87,weight))
    nt.links.new(old.math_node(nt,"MULTIPLY",alpha.links[0].from_socket,weight),alpha)


def wave_lines(nt,bsdf,bump,rot):
    # 月の方位の傾斜と波頭近傍のさざ波を組み合わせる。遠景は既存の鏡面反射に戻す。
    def mul(a,b):
        return old.math_node(nt,"MULTIPLY",a,b)
    geo=nt.nodes.new("ShaderNodeNewGeometry")
    depth=nt.nodes.new("ShaderNodeCameraData").outputs["View Distance"]
    plane=old.vector_node(nt,"MULTIPLY",rot.outputs[0],(.82,.125,.39))
    ripple=old.noise_texture(nt,plane,1.,3.,.55).outputs["Fac"]
    incoming=geo.outputs["Incoming"]
    cross=old.vector_node(nt,"DOT_PRODUCT",incoming,Z.cross(F))
    lateral=old.math_node(nt,"ABSOLUTE",cross,0.)
    glint=old.map_texture(nt,lateral,.107,.008)
    slope=old.vector_node(nt,"DOT_PRODUCT",bump.outputs[0],F)
    swell=old.vector_node(nt,"DOT_PRODUCT",geo.outputs["Normal"],F)
    high=old.math_node(nt,"ADD",ripple,mul(-.62,swell))
    crest=old.map_texture(nt,high,.54,.72)
    facet=old.map_texture(nt,slope,.07,-.13)
    silver=old.math_node(nt,"ADD",.074,mul(1.58,glint))
    line=mul(mul(crest,facet),mul(silver,old.map_texture(nt,depth,192.,61.)))
    nt.links.new(line,bsdf.inputs["Emission Strength"])
    bsdf.inputs["Emission Color"].default_value=(.58,.78,1.,1.)


def refine_night(cirrus,sea,sky):
    veil=cirrus["object"]
    veil.location.z=-16.5
    veil.scale.y*=.76
    for node in veil.active_material.node_tree.nodes:
        if node.type=="MAP_RANGE" and node.inputs[0].is_linked and node.inputs[0].links[0].from_node.type=="TEX_NOISE":
            node.inputs["From Min"].default_value-=.075
            node.inputs["From Max"].default_value-=.105
        if node.type=="EMISSION":
            node.inputs["Strength"].default_value=.405
    # 夜の鏡面反射専用。昼空と環境光を変更しない。
    ambient=sky["amb_strength"].links[0].to_node
    mix=ambient.outputs["Background"].links[0].to_node
    glossy=mix.inputs[2].links[0].from_node
    assert glossy.type=="BACKGROUND" and glossy!=ambient
    glossy.inputs["Strength"].default_value=.54
    # 水平線上に淡い青の空気層
    for node in bpy.context.scene.world.node_tree.nodes:
        if node.type=="VALTORGB":
            ramp=node.color_ramp.elements
            if len(ramp)==4 and abs(ramp[0].color[0]-.0022)<1.e-6:
                ramp[0].color=(.012,.030,.067,1.)
                ramp[1].position=.114
    nt=sea["ocean"].active_material.node_tree
    bsdf=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
    bump=next(n for n in nt.nodes if n.type=="BUMP")
    nt.links.new(bump.outputs[0],bsdf.inputs["Coat Normal"])
    bump.inputs["Strength"].default_value=.88
    bump.inputs["Distance"].default_value=.36
    bsdf.inputs["Coat Roughness"].default_value=.032
    # 奥行き方向に縮めた波紋を、カメラ移動と切り離した水面座標で評価する。
    rot=nt.nodes.new("ShaderNodeVectorRotate")
    rot.rotation_type="Z_AXIS"
    rot.inputs["Angle"].default_value=AZ-math.pi/2
    nodes=[n for n in nt.nodes if n.type=="VECT_MATH" and n.operation=="MULTIPLY"]
    nt.links.new(nodes[0].inputs[0].links[0].from_socket,rot.inputs[0])
    for node,scale in zip(nodes,[(.44,.09,.15),(1.92,.42,.47),(5.7,1.6,1.4)],strict=True):
        node.inputs[1].default_value=scale
        nt.links.new(rot.outputs[0],node.inputs[0])
    wave_lines(nt,bsdf,bump,rot)
    sea["glint_light"].data.angle=math.radians(1.18)
    for lamp in sea["side_fills"]:
        lamp.data.color=(.22,.4,.75)
        lamp.data.angle=math.radians(21.)
        ray=lamp.location-O
        ray.z=.24*ray.xy.length
        lamp.rotation_quaternion=(-ray).to_track_quat("-Z","Y")



def prepare(scene):
    assert scene.get("s03_shift")==-635 and "S03_Ocean_Hero" not in bpy.data.objects
    scene.frame_set(1)
    cam=scene.camera
    old._purge_dead_predecessor_objects(scene,cam)
    end=old._s02_cam_end_state(scene,cam)
    # 砂塵の後発オブジェクトは既存キーを残し、地上終了後は再出現を防ぐ。
    objects=[o for o in scene.objects if o.type in ("MESH","FONT","CURVE","VOLUME")]
    first={o:o.hide_render for o in objects}
    scene.frame_set(153)
    for obj in objects:
        last=obj.hide_render
        if obj.animation_data and obj.animation_data.action:
            action=obj.animation_data.action
            for fc in previous.first._fcurves(action):
                if fc.data_path=="hide_render":
                    for idx in reversed(range(len(fc.keyframe_points))):
                        p=fc.keyframe_points[idx]
                        if p.co.x>=154:
                            fc.keyframe_points.remove(p)
        set_keys(obj,"hide_render",((1,first[obj]),(153,last),(154,True)))
    scene.frame_set(1)
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    set_keys(cam.data,"clip_end",((1,400000.),(100,25000.)))
    set_keys(cam.data.dof,"focus_distance",((0,13.),(1,13.),(76,15.),(136,480.)))
    set_keys(cam.data.dof,"aperture_fstop",((0,20.),(1,20.),(76,22.),(136,128.)))
    set_keys(scene.render,"motion_blur_shutter",((0,.145),(1,.145),(76,.11),(148,.04),(184,.02),(336,.04)))
    stems=bpy.data.objects["Grass • low warm light across seed heads"].data
    stems.animation_data_clear()
    stems.energy=4.89
    old._relight_savanna_to_dusk(scene)
    dusk_fill()
    graze()
    sky=old._build_night_sky_blend(scene,ROOT)
    set_keys(sky["dusk_fac"],"default_value",((1,0.),(20,.36),(40,.70),(60,.93),(76,1.)))
    set_keys(sky["midnight_fac"],"default_value",((1,0.),(68,0.),(88,.10),(124,.8),(148,1.)))
    set_keys(sky["star_gain"],"default_value",((1,0.),(45,0.),(58,.42),(76,1.)))
    set_keys(sky["amb_strength"],"default_value",((1,.55),(34,.34),(76,.18),(148,.16),(336,.18)))
    return end,sky


def build_night(sky):
    radius=480*math.sin(math.radians(2.7))
    moon=water.build_nasa_lro_moon(name="S03_Full_Moon",radius=radius,azimuth_rad=AZ,previs_root=ROOT)
    moon_surface(moon["moon"])
    clear_halo(moon["halo"])
    cirrus=water.build_foreground_moon_cirrus(moon_root=moon["root"],radius=radius,azimuth_rad=AZ,previs_root=ROOT)
    sea=water.build_moonlit_ocean(center=O,azimuth_rad=AZ,start_frame=176,end_frame=336)
    for curve in previous.first._fcurves(sea["ocean"].animation_data.action):
        if curve.data_path.endswith(".time"):
            for point in curve.keyframe_points:
                point.interpolation="LINEAR"
    for name in ("moon","halo"):
        render_window(moon[name],48)
    set_keys(moon["visibility"],"default_value",((48,0.),(56,.14),(64,.42),(72,.84),(76,1.)))
    set_keys(moon["emit_strength"],"default_value",((48,.22),(76,.62),(184,.56),(316,.58)))
    set_keys(moon["halo_gain"],"default_value",((48,0.),(56,.04),(64,.16),(76,.32),(184,.32),(316,.30)))
    render_window(cirrus["object"],132)
    set_keys(cirrus["gain"],"default_value",((132,0.),(164,.49),(184,.69),(316,.54),(336,.52)))
    set_keys(cirrus["mapping"].inputs["Location"],"default_value",((132,(0.,0.,0.)),(336,(.20,.04,0.))))
    for light,a,b,c in [(sea["glint_light"],1.25,1.78,1.82),(sea["sky_fill"],.22,.34,.36),
                        *((o,.28,.46,.48) for o in sea["side_fills"])]:
        set_keys(light.data,"energy",((1,0.),(216,0.),(272,a),(316,b),(336,c)))
    refine_night(cirrus,sea,sky)
    return moon,sea


def ease(a,b,f):
    t=min(1,max(0,(f-a)/(b-a)))
    return t**3*(10-15*t+6*t*t)


def animate(scene,end,sky,moon,sea):
    camera=scene.camera
    prev=end["q0"]
    ocean=sea["ocean"]
    sea_start=ocean.location.copy()
    for f in range(337):
        lead=previous.track(635+f)[0]
        a=ease(5,76,f)
        savanna=previous.shot._camera_position(lead-5.60-1.7*a,-15.65+2.65*a,3.57-1.77*a)
        orbit=ease(1,76,f)
        pan=smoothstep(76,136,f)
        back=smoothstep(184,316,f)
        tail=smoothstep(316,336,f)
        elevation=18.-7.5*smoothstep(76,184,f)-2.9*back
        ray=old._bearing_vec(math.radians(113-7*pan),elevation)
        q11=old._bearing_vec(math.radians(88.5),3.).to_track_quat("-Z","Y")
        q12=ray.to_track_quat("-Z","Y")
        q13=old._bearing_vec(AZ,2.35-.15*tail).to_track_quat("-Z","Y")
        q=end["q1"].slerp(q11,orbit).slerp(q12,pan).slerp(q13,smoothstep(212,316,f))
        q @= Quaternion((0,0,1),math.radians(.4)*math.sin(math.pi*pan)**2)
        lens=26.6-3.4*orbit+114.8*smoothstep(100,184,f)**1.35-93*smoothstep(188,292,f)-1.5*tail
        # 夜の海側では共通の原点を移す。水平線が画面に入る前に完了させる。
        offset=264*ease(148,184,f)
        retreat=36*back
        descent=14.8*back
        if f>280:
            start=smoothstep(184,316,280)
            x=(280-184)/(316-184)
            slope=6*x*(1-x)/132.
            t=(f-280)/56.
            def continuation(distance,end):
                return distance*start+(end-distance*start)*t*t*(3-2*t)+distance*slope*56*t*(1-t)**2
            retreat=continuation(36.,42.)
            descent=continuation(14.8,15.6)
        night=O+F*(24-retreat)+Z*(26-descent-264)
        position=savanna.lerp(night,ease(107,184,f))+offset*Z
        if f<2:
            position,q,lens=end[f"p{f}"],end[f"q{f}"],end[f"l{f}"]
        q.make_compatible(prev)
        prev=q
        camera.location=position
        camera.rotation_quaternion=q
        camera.data.lens=lens
        camera["stage_offset_z"]=offset
        for prop in ("location","rotation_quaternion",'["stage_offset_z"]'):
            camera.keyframe_insert(prop,frame=f)
        camera.data.keyframe_insert("lens",frame=f)
        moon["root"].location=position+480*ray
        moon["root"].keyframe_insert("location",frame=f)
        moon["moon"].rotation_quaternion=q12
        moon["moon"].keyframe_insert("rotation_quaternion",frame=f)
        for socket,value in zip(sky["moon_bearing_node"].inputs,ray):
            socket.default_value=value
            socket.keyframe_insert("default_value",frame=f)
        ocean.location=sea_start+(offset-264)*Z
        ocean.keyframe_insert("location",frame=f)


def build_scene():
    if not BASE.exists():
        seed()
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    scene=bpy.context.scene
    end,sky=prepare(scene)
    moon,sea=build_night(sky)
    animate(scene,end,sky,moon,sea)
    audit={}
    for f in [0,1,2,76,184,316,335,336]:
        scene.frame_set(f)
        cam=scene.camera
        row=dict(camera_world=[list(r) for r in cam.matrix_world],lens=cam.data.lens,
                 moon=list(moon["root"].location),wave=sea["ocean"].modifiers["Ocean"].time)
        if f<=1:
            reference=HANDOFF if f else HANDOFF["previous"]
            row["camera_delta"]=float(np.max(np.abs(np.asarray(cam.matrix_world)-reference["camera_world"])))
            row["actors_delta"]={key:float(np.max(np.abs(np.asarray(scene.objects[key].matrix_world)-item["world"])))
                                 for key,item in reference["actors"].items()}
            print("ENTRY",row,flush=True)
        audit[f]=row
    (OUT/"entry_check.json").write_text(json.dumps(audit,indent=2))
    scene.frame_set(1)
    return scene


if __name__=="__main__":
    from scene3_feet import plant
    scene=build_scene()
    plant(scene,OUT/'support_2.json')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"motion_iter_2.blend"))
