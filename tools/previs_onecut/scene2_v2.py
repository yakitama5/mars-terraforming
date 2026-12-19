"""Scene 2 v2。旧版の演技・空・走路を共有し、入力素材と前作からの接続を差し替える。"""
import json
import math
import sys
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import scene1_v2 as first
import v2_asset_loader as loader
from v4 import s02_performers as cast, s02_terrain as terrain, s02_ridges as ridges, s02_skies as sky
from v4.scenes import s02_mars_sun_savanna as shot

ASSETS = ROOT / "assets"
OUT = ASSETS / "v2_gallery_models/_pipeline_runs/scene02"
KEYS = (93, 256, 469, 585, 624)


def endpoint(scene, *_):
    data = json.loads((OUT.parent / "scene01/handoff.json").read_text())
    first.build_world(scene)
    sun = first.sun_dirs()[0]
    group, body = first.build_mars(scene, sun)
    light = first.mk_light(scene, "Sun_Mars", "SUN", (1, .96, .90), 5.3, direction=sun, link=group)
    sky.set_keys(light.data, "energy", [(1, 5.3), (92, 5.3), (150, 0)])
    nt = body.active_material.node_tree
    rim = first.principled(body.active_material).inputs["Emission Strength"]
    if not rim.is_linked:
        value = nt.nodes.new("ShaderNodeValue").outputs[0]
        value.default_value = rim.default_value
        nt.links.new(value, rim)
    shell = bpy.data.objects["Mars_atmosphere"]
    shell.parent = body
    shell.location = (0, 0, 0)
    sky.render_window(shell, 1, 127)
    nt = shell.active_material.node_tree
    factor = next(n for n in nt.nodes if n.type == "MIX_SHADER").inputs[0]
    fade = nt.nodes.new("ShaderNodeValue").outputs[0]
    sky.set_keys(fade, "default_value", [(1, 1), (67, 1), (127, 0)])
    nt.links.new(terrain.math_node(nt, "MULTIPLY", factor.links[0].from_socket, fade), factor)
    cam = first.build_camera(scene)
    cam.rotation_mode = "QUATERNION"
    cam.matrix_world = Matrix(data["camera_world"])
    cam.data.lens = data["lens_mm"]
    titles = first.build_title(scene, cam)
    glint = first.build_glint(scene)
    scene.frame_set(data["frame"])
    for obj in titles + [glint]:
        obj.animation_data_clear()
        sky.render_window(obj, 1, 45)
        nt = obj.active_material.node_tree
        nt.animation_data_clear()
        socket = (next(n for n in nt.nodes if n.type == "VALUE").outputs[0] if obj in titles
                  else next(n for n in nt.nodes if n.type == "EMISSION").inputs["Strength"])
        sky.set_keys(socket, "default_value", [(1, socket.default_value), (45, 0)])
    start = (cam.location.copy(), cam.rotation_quaternion.copy(), cam.data.lens)
    return {"camera": cam, "mars": {"object": body, "material": body.active_material}}, start


def join_orbit(scene, cam, start, body):
    previous = start[1]
    for f in range(1, 154):
        t = min(1, max(0, (f-45)/108))
        u = t**3*(10-15*t+6*t*t)
        pos, rot, lens = shot._camera_pose(f)
        cam.location = start[0].lerp(pos, u)
        cam.data.lens = lens = start[2] + u*(lens-start[2])
        q = start[1].slerp(rot, u) @ Quaternion((0, 0, 1), .009*math.sin(math.pi*u)**2)
        q.make_compatible(previous)
        previous = q
        cam.rotation_quaternion = q
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        x = shot._at(((1,.5),(45,.5),(93,.54),(153,.67)), f)
        y = shot._at(((1,.5),(45,.5),(93,.48),(153,.38)), f)
        ray = q @ Vector(((x-.5)*36, (.5-y)*20.25, -lens)).normalized()
        ray = ray.slerp(shot.SUN_DIRECTION.normalized(), terrain.smoothstep(112, 153, f))
        diameter = shot._at(((1,.925),(45,.925),(93,.61),(123,.25),(153,.09)), f)
        radius = first.P.MARS_DIST_M * math.sin(math.atan(diameter*20.25/(2*lens)))
        origin = Vector(first.P.MARS_DIR * first.P.MARS_DIST_M)
        body.location = origin.lerp(cam.location + ray*first.P.MARS_DIST_M, terrain.smoothstep(45, 65, f))
        body.scale = (1 + terrain.smoothstep(45,65,f)*(radius/first.P.MARS_RADIUS_M-1),)*3
        body.keyframe_insert("scale", frame=f)
        body.keyframe_insert("location", frame=f)
    scene.frame_set(1)


def tree(key, **kwargs):
    root = loader.load_v2_asset("p4_07" if "_a_hero" in key else "p4_08", ground=True, center_xy=True)
    low, high = loader.world_bounds(root)
    root.scale /= float(high[2]-low[2])
    objs = list(root.children_recursive)
    return dict(root=root, objects=objs, meshes=[o for o in objs if o.type=="MESH"])


def rocks(_):
    for key,x,y,size in [("p4_09",164,668,12), ("p4_10",-42,91,6), ("p4_12",8,17,1.1)]:
        root = loader.load_v2_asset(key, target_size_m=size, ground=True, center_xy=True)
        root.location = terrain.stage(x,y,terrain.height(x,y)-.12*size)
        root.rotation_euler.z = .51
        bpy.context.view_layer.update()
        # 地形側で全オブジェクトを一括で動かすため階層を平坦化。
        for obj in list(root.children_recursive):
            world = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = world


def spear(*, length, **kwargs):
    model = loader.load_v2_asset("p4_05", target_size_m=length)
    meshes = [o for o in model.children_recursive if o.type=="MESH"]
    points = loader._mesh_points(meshes)
    axis = np.linalg.eigh(np.cov(points.T))[1][:,-1]
    if axis[2] < 0:
        axis *= -1
    axial = points @ axis
    midpoint = (axial.max()+axial.min())/2
    grip = points[np.abs(axial-midpoint+.18)<.045].mean(axis=0)
    center = grip + axis*(midpoint - grip@axis)
    staff = bpy.data.objects.new("Spear grip", None)
    bpy.context.collection.objects.link(staff)
    rot = Vector(axis).rotation_difference(Vector((1,0,0)))
    model.parent = staff
    model.rotation_mode = "QUATERNION"
    model.rotation_quaternion = rot
    model.location = -(rot @ Vector(center))
    return dict(root=staff, meshes=meshes)


def running_posture(index):
    # 20f以降は両足が静止する。走り出しの胸の回転を往復で閉じ、脚の走行周期に同期。
    path = ASSETS / f"motion_cache/scene02_p4_0{index}_run.fbx"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path))
    imported = set(bpy.data.objects)-before
    arm = next(o for o in imported if o.type=="ARMATURE")
    spine = arm.pose.bones["Spine01"]
    rest = arm.matrix_world.to_quaternion() @ spine.bone.matrix_local.to_quaternion()
    poses = []
    for frame in range(2,17):
        bpy.context.scene.frame_set(frame)
        poses.append(rest @ spine.matrix_basis.to_quaternion() @ rest.inverted())
    bpy.data.batch_remove(ids=tuple(imported))
    bpy.data.orphans_purge(do_recursive=True)
    return poses


def mix_spine(arm, poses):
    action = arm.animation_data.action
    bag = action.layers[0].strips[0].channelbag(arm.animation_data.action_slot)
    spine = arm.pose.bones["Spine01"]
    basis = arm.matrix_world.to_quaternion() @ spine.bone.matrix_local.to_quaternion()
    channels = [bag.fcurves.find(spine.path_from_id("rotation_quaternion"), index=i) for i in range(4)]
    a,b = action.frame_range
    for keys in zip(*(c.keyframe_points for c in channels), strict=True):
        phase = (keys[0].co.x-a)/(b-a)
        p = (1-math.cos(math.tau*phase))*.5*(len(poses)-1)
        i = min(int(p), len(poses)-2)
        source = basis.inverted() @ poses[i].slerp(poses[i+1], p-i) @ basis
        merged = Quaternion(tuple(k.co.y for k in keys)).slerp(source,.38)
        for k,v in zip(keys,merged):
            k.co.y = v


def volume_compatibility():
    # Blender 5.3.1 の Cycles はボリューム内 MixRGB の最適化時に落ちる。
    for mat in bpy.data.materials:
        nt = mat.node_tree
        if not nt or not any(n.type == "OUTPUT_MATERIAL" and n.inputs["Volume"].is_linked for n in nt.nodes):
            continue
        for node in list(nt.nodes):
            if node.type != "MIX_RGB" or node.blend_type != "MIX":
                continue
            fac, a, b = [s.links[0].from_socket if s.is_linked else
                         (s.default_value if i == 0 else tuple(s.default_value[:3]))
                         for i,s in enumerate(node.inputs[:3])]
            diff = sky.vector_node(nt,"SUBTRACT",b,a)
            mix = sky.vector_node(nt,"ADD",a,sky.vector_node(nt,"SCALE",diff,fac))
            for link in list(node.outputs[0].links):
                nt.links.new(mix,link.to_socket)
            nt.nodes.remove(node)



def refine_mammoth(body, fur):
    # 鼻先は Head_2〜5 の既存キーフレームのみで追従させ、二重の折り返しを防ぐ。
    for obj in (body,fur):
        obj.data.shape_keys.key_blocks["Trunk lifts into the gallop"].mute=True
    # 骨の局所座標で前方へ曲げる。既存の追従位相を残す。
    arm = next(m.object for m in body.modifiers if m.type=="ARMATURE")
    state = arm.animation_data
    bag = state.action.layers[0].strips[0].channelbag(state.action_slot)
    for i,degrees in enumerate((5.,5.,4.,3.),2):
        bone = arm.pose.bones[f"tripo::Head_{i}"]
        basis = arm.matrix_basis.to_quaternion() @ bone.bone.matrix_local.to_quaternion()
        axis = basis.inverted() @ Vector((0,-1,0))
        path = bone.path_from_id("rotation_quaternion")
        curves = [bag.fcurves.find(path,index=k) for k in range(4)]
        for keys in zip(*(c.keyframe_points for c in curves),strict=True):
            amount = terrain.smoothstep(490,560,keys[0].co.x)
            q = Quaternion(axis,math.radians(degrees)*amount) @ Quaternion(tuple(k.co.y for k in keys))
            for k,value in zip(keys,q):
                k.co.y=value
        for c in curves:
            c.update()

    # UVの切れ目で分離された頂点を座標でまとめ、変位は同位置の点に共有する。
    mesh = body.data
    xyz = np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get("co",xyz.ravel())
    unique, first_ids, index = np.unique(xyz,axis=0,return_index=True,return_inverse=True)
    index = index.ravel()
    limbs = {g.index for g in body.vertex_groups if "_Limb_" in g.name}
    mask = np.zeros(len(unique),np.float32)
    for i in np.flatnonzero((unique[:,2]>.016)&(unique[:,2]<.31)):
        vertex = mesh.vertices[int(first_ids[i])]
        z = vertex.co.z
        weight = sum(g.weight for g in vertex.groups if g.group in limbs)
        mask[i] = min(1.,weight)*terrain.smoothstep(.016,.042,z)*(1-terrain.smoothstep(.23,.31,z))
    edges = np.empty((len(mesh.edges),2),np.int32)
    mesh.edges.foreach_get("vertices",edges.ravel())
    a,b = index[edges].T
    a,b = np.concatenate((a,b)),np.concatenate((b,a))
    selected = (mask[a]>0)&(a!=b)
    a,b = a[selected],b[selected]
    count = np.maximum(np.bincount(a,minlength=len(unique)),1)
    pts = unique.astype(np.float64)
    for _ in range(22):
        for j in range(3):
            avg = np.bincount(a,weights=pts[b,j],minlength=len(unique))/count
            pts[:,j] += .67*mask*(avg-pts[:,j])
    delta = pts-unique
    delta *= np.minimum(1.,.012/np.maximum(np.linalg.norm(delta,axis=1),1.e-8))[:,None]
    offset = delta[index].astype(np.float32)
    seam_error = float(np.abs(offset-offset[first_ids[index]]).max())
    pad_error = float(np.abs(offset[xyz[:,2]<=.016]).max())
    assert seam_error == pad_error == 0
    print("S02 ankle check",len(xyz),"vertices",len(unique),"unique",
          int(np.count_nonzero(mask)),"leg sites",seam_error,"seam",pad_error,"sole",flush=True)
    correction = body.shape_key_add(name="Shared ankle surface",from_mix=False)
    correction.data.foreach_set("co",(xyz+offset).ravel())
    correction.value=1.


def soften_pad(body):
    nt = body.active_material.node_tree
    for node in list(nt.nodes):
        if node.type=="BUMP":
            if node.label=="Dry creases in the sole":
                node.inputs["Strength"].default_value=.14
                node.inputs["Distance"].default_value=.004
                compressed = node.inputs["Height"].links[0].from_node.inputs[1].links[0].from_socket
                for link in list(compressed.links):
                    if link.to_node.type=="MIX_RGB":
                        nt.links.new(terrain.math_node(nt,"MULTIPLY",compressed,.22),link.to_socket)
            else:
                node.inputs["Strength"].default_value=.31


def soften_coat(fur):
    # 一房ごとの中心線を滑らかにし、毛根位置は変えずに先端まで細くする。
    for block in fur.data.shape_keys.key_blocks:
        points = np.empty(len(block.data)*3, np.float32)
        block.data.foreach_get("co", points)
        strands = points.reshape(-1,5,2,3)
        center = strands.mean(axis=2,keepdims=True)
        width = strands-center
        center[:,1:-1] = .23*center[:,:-2]+.54*center[:,1:-1]+.23*center[:,2:]
        ground = center[:,:1,:,2:]
        low = np.clip((ground-ground.min()) / max(np.ptp(ground)*.32,.001),0,1)
        strands[:] = center[:,:1]+(.41+.28*low)*(center-center[:,:1])+(.29+.17*low)*width
        block.data.foreach_set("co",points)
    attr = fur.data.attributes["strand_shade"]
    values = np.empty(len(attr.data),np.float32)
    attr.data.foreach_get("value",values)
    attr.data.foreach_set("value",values*.74)
    fur.data.update()


def graze_track():
    # 走路と横並走カメラの間だけ草丈を下げる。着地直下の草穂は維持。
    axes = np.asarray([terrain.direction(*terrain.track(1,0),0),
                       terrain.direction(*terrain.track(0,1),0)])
    for mesh in bpy.data.meshes:
        size = mesh.attributes.get("tuft_size")
        if size is None:
            continue
        xyz = np.empty(len(size.data)*3,np.float32)
        mesh.vertices.foreach_get("co",xyz)
        along,side = (xyz.reshape(-1,3)@axes.T).T
        weight = np.clip((along+1.1)/2.0,0,1)*np.clip((26-along)/5,0,1)
        weight *= np.clip((6.5-side+.45*np.sin(along*1.4))/5,0,1)*np.clip((side+16)/4,0,1)
        size.data.foreach_get("vector",xyz)
        # 横風で穂先の幅も高さに転じる。レンズ付近は全軸を縮める。
        field = xyz.reshape(-1,3)
        # 蹄の軌跡から外れた草は風の向きと株ごとの濃淡で境界をぼかす。
        patchiness = np.sin(along*1.7+side*.9)*np.sin(side*1.85-along*.55)
        bank = np.clip((-side-2.5+.7*patchiness)/4.8,0,1)
        width = .63-.29*bank+.042*patchiness
        field[:,:2] *= (1-(width*weight)[:,None])
        field[:,2] *= 1-(.76-.38*bank+.051*patchiness)*weight
        adjacent = np.clip((1.6-np.hypot(along+.57,side-.12))/1.0,0,1)
        field *= (1-.64*adjacent[:,None])
        recovery = mesh.attributes.get("meadow_recovery")
        if recovery is not None:
            gain = np.empty(len(size.data),np.float32)
            recovery.data.foreach_get("value",gain)
            gain *= 1-.98*weight
            recovery.data.foreach_set("value",gain)
        size.data.foreach_set("vector",xyz)
        mesh.update()


def tune_camera(frame):
    pos, q, lens = BASE_POSE(frame)
    motion = shot.motion_frame(frame)
    ease = terrain.smoothstep
    high = ease(190,254,frame)*(1-ease(258,300,frame))
    passage = ease(454,469,frame)*(1-ease(475,486,frame))
    q = q @ Quaternion((1,0,0), math.radians(5.8*high+6.6*passage))
    pos += q @ Vector((-.025*passage,0,.078*passage))
    pan = ease(395,438,motion)
    if pan:
        travel = ease(399,442,motion)
        wide = ease(439,488,motion)
        lead = cast.runner_track(frame)[0]
        rail = shot._camera_position(lead-6.9+1.3*wide,-10.5-5.15*wide,1.78+1.79*wide)
        aim = shot._camera_position(lead-4.42+1.27*wide,0,1.40)
        pos = pos.lerp(rail,travel)
        q = q.slerp((aim-rail).to_track_quat("-Z","Y"),pan)
        lens += (22.65+3.95*wide-lens)*travel
    return pos,q,lens


BASE_POSE = shot._camera_pose
BASE_TRACK = cast.runner_track
BASE_CARRY = cast._carry_spear


def track(frame, trail=0., lane=0.):
    distance, cross = BASE_TRACK(frame,trail,lane)
    open_up = terrain.smoothstep(516,586,frame)
    if trail:
        i = cast.PURSUIT_LAYOUT.index((trail,lane))
        distance += open_up*(.85,-.35,-1.33)[i]
        cross += open_up*(.01,.28,-.07)[i]
    return distance,cross


def carry(arm, pose, forward, axis, cycle, frame, clearance, lift):
    blend = terrain.smoothstep(537,575,frame)
    side = Vector((0,0,1)).cross(forward)
    nearest = pose[3]=="L"
    tilt = .29 if nearest else (.69 if axis.z>.47 else .16)
    target = forward + side*(.24 if nearest else -.18)
    target.z += tilt + .042*math.sin(math.tau*cycle/60)
    BASE_CARRY(arm,pose,forward,axis.slerp(target.normalized(),blend),cycle,frame,
               clearance+.035*blend,lift*(1-.91*blend))


def corona(body,start):
    sky.ignition_corona(body,start)
    nt = bpy.context.object.active_material.node_tree
    gen = next(n for n in nt.nodes if n.type=="TEX_COORD").outputs["Generated"]
    radius = sky.vector_node(nt,"DISTANCE",gen,(.5,.5,.5))
    noise = terrain.noise_texture(nt,gen,23.,3.).outputs[0]
    edge = terrain.math_node(nt,"ADD",radius,terrain.math_node(nt,"MULTIPLY",noise,.047))
    fade = terrain.math_node(nt,"SUBTRACT",1.,terrain.map_texture(nt,edge,.451,.502))
    strength = next(n for n in nt.nodes if n.bl_idname=="ShaderNodeVolumePrincipled").inputs["Emission Strength"]
    nt.links.new(terrain.math_node(nt,"MULTIPLY",strength.links[0].from_socket,fade),strength)


def merge_sun(scene,body):
    # ワールドの太陽を発光前から火星の視線に追従させ、点火後に天球上で固定。
    nt = scene.world.node_tree
    sun = next(n for n in nt.nodes if n.label == "Fixed world bearing of the Sun")
    for frame in range(106,154):
        scene.frame_set(frame)
        ray = (body.matrix_world.translation-scene.camera.matrix_world.translation).normalized()
        if frame == 153:
            ray = sky.SUN_DIRECTION
        for socket,value in zip(sun.inputs,ray):
            socket.default_value=value
            socket.keyframe_insert("default_value",frame=frame)
    # 太陽専用の発光系統だけを変更。登場時の光芒の広がりを抑える。
    nearby={sun}
    for _ in range(6):
        nearby.update({link.to_node for n in nearby for out in n.outputs for link in out.links})
    disc=next(n for n in nearby if n.type=="BACKGROUND")
    gain=disc.inputs["Strength"].links[0].from_node
    before=gain.inputs[0].links[0].from_socket
    ramp=nt.nodes.new("ShaderNodeValue").outputs[0]
    sky.set_keys(ramp,"default_value",[(106,0.),(115,.05),(125,.28),(137,.78),(149,1.),(153,1.)])
    nt.links.new(terrain.math_node(nt,"MULTIPLY",before,ramp),gain.inputs[0])
    scene.frame_set(1)


def settle_footfall(scene,mammoth):
    # 旧版の二重補間を一本の姿勢補間にし、接地の振動だけを最後に重ねる。
    cam=scene.camera
    _,x,y=mammoth["near_hoof"]
    anchor=shot._camera_position(-.626,-.241,.66)
    aim=terrain.stage(x-.08,y-.045,terrain.height(x,y)+.15)
    down=(aim-anchor).to_track_quat("-Z","Y")
    base=tune_camera(433)
    prev=base[1]
    for f in range(433,477):
        motion=shot.motion_frame(f)
        amount=terrain.smoothstep(433,450,f)*(1-terrain.smoothstep(453,475,f))
        if f<453:
            position,angle,lens=base
        else:
            position,angle,lens=tune_camera(max(f,469))
            position=position-Vector((0,0,shot._underpass_drop(shot.motion_frame(max(f,469)))))
        position=position.lerp(anchor,amount)
        angle=angle.slerp(down,amount)
        offset,shake=shot._ground_tremor(f,position,angle,mammoth["footfalls"])
        q=angle@shake
        q.make_compatible(prev)
        prev=q
        cam.rotation_quaternion=q
        cam.location=position+offset
        cam.data.lens=lens+(20.3-lens)*amount
        cam.keyframe_insert("location",frame=f)
        cam.keyframe_insert("rotation_quaternion",frame=f)
        cam.data.keyframe_insert("lens",frame=f)
    scene.frame_set(1)


def build_scene(extend_frames=0):
    scene = first.reset_scene()
    first.setup_cycles(scene,32)
    poses = {f"hunter_{name}":running_posture(i) for i,name in enumerate("abc",2)}
    original = cast._import_runner
    def runner(key, *args):
        asset = original(key, *args)
        if key in poses:
            mix_spine(asset["armature"],poses[key])
        print("Imported", key, flush=True)
        return asset

    clips = {f"anim_hunter_{name}_run": str(ASSETS/"tripo/wave1"/f"char_hunter{suffix}_run_inplace.glb")
             for name,suffix in zip("abc",["","_b","_c"])}
    # 旧版の再現性を維持し、組立中のみ v2 の供給元を使用。
    with ExitStack() as stack:
        stack.enter_context(patch.dict(cast.TRIPO_ASSETS, clips))
        for module,name,value in [(shot,"_camera_pose",tune_camera), (cast,"runner_track",track),
                                  (shot,"runner_track",track), (cast,"_carry_spear",carry),
                                  (shot,"ignition_corona",corona), (shot,"frozen_endpoint",endpoint), (sky,"MARS_RADIUS",first.P.MARS_RADIUS_M),
                                  (cast,"_import_runner",runner),(terrain,"load_tripo_asset",tree),
                                  (ridges,"_sandstone_shelves",rocks),(cast,"build_clean_prehistoric_spear",spear)]:
            stack.enter_context(patch.object(module,name,value))
        result = shot.build_scene(scene,tripo_dir=ASSETS/"tripo_blender",previs_root=ROOT,extend_frames=extend_frames)
    cam = result["camera"]
    join_orbit(scene,cam,(cam.location.copy(),cam.rotation_quaternion.copy(),cam.data.lens),result["mars"]["object"])
    scene.render.use_persistent_data = False
    scene.render.use_simplify = True
    scene.cycles.texture_limit_render = "2048"
    refine_mammoth(*result["mammoth"]["lit_meshes"])
    merge_sun(scene,result["mars"]["object"])
    settle_footfall(scene,result["mammoth"])
    soften_pad(result["mammoth"]["lit_meshes"][0])
    soften_coat(result["mammoth"]["lit_meshes"][1])
    graze_track()
    sky.set_keys(result["landscape"],"delta_location",[(215,(0,0,-40)),(256,(0,0,-19)),(281,(0,0,0))])
    sky.set_keys(result["lights"][5].data,"energy",[(452,7.2),(471,8.8),(493,6.0)])
    bounce = first.mk_light(scene,"Dusty ground bounce","SUN",(1.,.77,.54),0.,
                            direction=Vector((.11,.32,.94)).normalized())
    bounce.data.angle=math.radians(76)
    bounce.data.use_shadow=False
    sky.set_keys(bounce.data,"energy",[(1,0.),(521,0.),(576,.26),(636,.29)])
    volume_compatibility()
    return scene, result


if __name__ == "__main__":
    scene,_ = build_scene()
    scene.render.resolution_x, scene.render.resolution_y = 960,540
    scene.cycles.max_bounces = 3
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 3.0
    scene.render.use_motion_blur = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"motion_iter_2.blend"), compress=False)
