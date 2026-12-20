"""本番シーンをパック、別のBlender起動で再読込・照合する。"""
import hashlib
import json
from pathlib import Path
import sys

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def night_state(sc, frame):
    import math
    from mathutils import Vector
    from v4.scenes import s04_workshop_to_pad as next_scene
    moon=sc.objects["S03_Full_Moon"]
    ocean=sc.objects["S03_Ocean_Hero"]
    mod=ocean.modifiers["Ocean"]
    cloud=sc.objects["S03_Moon_CirrusVeil"]
    def get_value(obj,label):
        return next(n for n in obj.active_material.node_tree.nodes if n.label==label).outputs[0].default_value
    mapping=next(n for n in cloud.active_material.node_tree.nodes if n.type=="MAPPING")
    image=next(n.image for n in moon.active_material.node_tree.nodes if n.type=="TEX_IMAGE" and n.image)
    assert image.packed_file
    cam=sc.camera.matrix_world
    center=moon.matrix_world.translation
    ray=(center-cam.translation).normalized()
    q=cam.to_quaternion()
    origin=next_scene.S03_CAM_LOC.copy()
    origin.z=next_scene.OCEAN_LEVEL_Z
    origin+=18*Vector((math.sin(next_scene.MOON_AZIMUTH),math.cos(next_scene.MOON_AZIMUTH),0.))
    result=dict(camera_quaternion_wxyz=list(q),
        moon=dict(position=list(center),direction=list(ray),rotation=list(moon.matrix_world.to_quaternion()),
                  radius_m=moon.dimensions.x/2,image=image.name,image_sha256=hashlib.sha256(image.packed_file.data).hexdigest(),
                  emission=get_value(moon,"Moon_Emit_Strength"),halo=get_value(sc.objects["S03_Full_Moon_Halo"],"Moon_Halo_Gain")),
        cloud=dict(mapping=list(mapping.inputs["Location"].default_value),position=list(cloud.matrix_world.translation),
                   local=list(cloud.location),scale=list(cloud.scale),gain=get_value(cloud,"Cirrus_Veil_Gain")),
        ocean=dict(center=list(origin),position=list(ocean.location),wave_time=mod.time,seed=mod.random_seed,
                   resolution=mod.resolution,scale=mod.wave_scale,alignment=mod.wave_alignment,
                   spatial_size=mod.spatial_size,repeat=[mod.repeat_x,mod.repeat_y],wind=mod.wind_velocity,
                   displacement=mod.choppiness,direction=mod.wave_direction),
        lights={o.name:dict(energy=o.data.energy,color=list(o.data.color),angle=o.data.angle,
                            rotation=list(o.matrix_world.to_quaternion()),specular=o.data.specular_factor)
                for o in sc.objects if o.type=="LIGHT" and o.name.startswith(("S03_Ocean","S03_Moon"))},
        continuity="Scene04はScene03の月面・薄雲・海・Worldを継承。旧Scene04の月材質・薄雲ゲイン・反射灯角度は置換が必要。")
    if frame==sc.frame_end:
        target=next_scene.S03_CAM_QUAT.normalized()
        delta=dict(position=(cam.translation-next_scene.S03_CAM_LOC).length,
                   rotation=min((q-target).magnitude,(q+target).magnitude),
                   lens=abs(sc.camera.data.lens-next_scene.S03_CAM_LENS),
                   wave=abs(mod.time-(1.+160./24.)))
        assert max(delta.values())<.00002,delta
        assert abs((center-cam.translation).length-480.)<.0001
        result["scene04_delta"]=delta
    return result


def state(sc, frame):
    sc.frame_set(frame)
    cam=sc.camera
    dof=cam.data.dof
    result=dict(frame=frame,fps=sc.render.fps,camera_world=[list(r) for r in cam.matrix_world],
                lens_mm=cam.data.lens,sensor_mm=cam.data.sensor_width,
                color=[sc.view_settings.view_transform,sc.view_settings.look,sc.view_settings.exposure],
                dof=dict(active=dof.use_dof,distance=dof.focus_distance,fstop=dof.aperture_fstop),
                shutter=sc.render.motion_blur_shutter)
    if sc.objects.get("AUR_glass_aft_flank_1") and sc.objects.get("Lunar noon"):
        from scene7_state import state as finale_state
        result.update(finale_state(sc))
    elif sc.objects.get("Lunar noon"):
        from scene6_state import state as lunar_state
        result.update(lunar_state(sc))
    elif sc.objects.get("F1 port 0"):
        from scene5_state import state as launch_state
        result.update(launch_state(sc))
    elif sc.objects.get("Workshop_Root") and frame>=332:
        from scene4_state import pad_state
        result.update(pad_state(sc))
    elif sc.objects.get("S03_Full_Moon"):
        result.update(night_state(sc,frame))
    elif sc.objects.get("Woolly Mammoth"):
        from v4.s02_timing import motion_frame,look_frame
        from v4.s02_mammoth_motion import gait_phase
        from v4.s02_skies import SUN_DIRECTION
        result.update(motion=motion_frame(frame),look=look_frame(frame),grass_frame=frame,
                      mammoth_phase=gait_phase(motion_frame(frame)),sun_direction=list(SUN_DIRECTION))
        actors={}
        for name in ["Woolly Mammoth","Hunter A","Hunter B","Hunter C"]:
            root=sc.objects[name]
            arm=next(o for o in root.children if o.type=="ARMATURE")
            a,b=arm.animation_data.action.frame_range
            actors[name]=dict(world=[list(r) for r in root.matrix_world],
                              cycle_frame=a+(frame-a)%(b-a) if name.startswith("Hunter") else frame)
        result["actors"]=actors
    return result


def audit(sc):
    assert bpy.app.version[:3]==(5,3,1)
    assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage,
            sc.render.fps,sc.frame_start)==(1280,720,100,24,1)
    assert sc.render.engine=="CYCLES" and sc.render.image_settings.file_format=="PNG"
    assert sc.cycles.use_adaptive_sampling and sc.cycles.use_denoising
    external=list(bpy.utils.blend_paths(absolute=True,packed=False))
    if sc.objects.get("S03_Ocean_Hero"):
        ocean=sc.objects["S03_Ocean_Hero"].modifiers["Ocean"]
        assert not ocean.is_cached and not ocean.filepath
        # Blender は空の未ベイクキャッシュ名も一覧に含める。
        if external==[""]:
            external=[]
    if external:
        raise ValueError(external)
    volumes={}
    for volume in bpy.data.volumes:
        if not volume.packed_file or not volume.grids.load() or "density" not in volume.grids:
            raise ValueError(volume.name)
        volumes[volume.name]=volume.packed_file.size
    return dict(settings=dict(samples=sc.cycles.samples,adaptive=sc.cycles.adaptive_threshold,
                    denoise=sc.cycles.use_denoising,motion_blur=sc.render.use_motion_blur,
                    bounces=sc.cycles.max_bounces,volume_bounces=sc.cycles.volume_bounces),
                volumes=volumes,images=sum(bool(i.packed_file) for i in bpy.data.images),
                external=external,frames=sc.frame_end,
                snapshots=[state(sc,f) for f in (1,sc.frame_end-1,sc.frame_end)])


def pack(sc,path):
    sc.frame_set(1)
    if sc.objects.get("S03_Full_Moon"):
        assert sc.render.engine=="CYCLES" and sc.render.use_motion_blur
        assert sc.frame_end==(432 if sc.objects.get("Workshop_Root") else 336) and sc.objects["S03_Ocean_MoonGlint"].data.specular_factor==1.
        sc.render.resolution_x,sc.render.resolution_y=1280,720
        sc.render.resolution_percentage=100
        sc.cycles.samples=64
        ocean=sc.objects["S03_Ocean_Hero"].modifiers["Ocean"]
        assert not ocean.is_cached
        ocean.filepath=""
    if sc.objects.get("Lunar noon"):
        finale=bool(sc.objects.get("AUR_glass_aft_flank_1"))
        assert sc.frame_end==(264 if finale else 192) and sc.render.use_motion_blur
        if finale:
            # 題字の表示時刻でメッシュ化して外部フォント依存を解消。
            sc.frame_set(228)
            assert sc.objects["title"].data.body=="Dear Mars"
            sc.cycles.transparent_max_bounces=max(16,sc.cycles.transparent_max_bounces)
        sc.cycles.samples=64
        sc.cycles.max_bounces=6
        sc.cycles.volume_bounces=2
        sc.cycles.volume_step_rate=.5
        sc.cycles.sample_clamp_indirect=4.
        sc.cycles.caustics_reflective=False
        sc.cycles.caustics_refractive=False
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.028
    sc.cycles.adaptive_min_samples=8
    if sc.objects.get("F1 port 0"):
        assert sc.frame_end==288 and sc.cycles.samples==64
        assert sc.cycles.volume_step_rate<=.35 and sc.cycles.volume_bounces>=8
    sc.cycles.use_denoising=True
    sc.cycles.denoiser="OPENIMAGEDENOISE"
    sc.cycles.device="GPU"
    sc.render.use_persistent_data=True
    sc.render.filepath="//frames/frame_"
    sc.render.image_settings.compression=20
    sc.render.image_settings.color_mode="RGB"
    for obj in list(sc.objects):
        if obj.type=="FONT":
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active=obj
            bpy.ops.object.convert(target="MESH")
    bpy.data.orphans_purge(do_recursive=True)
    if sc.objects.get("Workshop_Root"):
        # Append元の弱参照を独立化する。既にパック済みの画像もデータを保持したまま複製。
        assert not bpy.data.libraries
        for old in list(bpy.data.user_map()):
            if not old.library_weak_reference:
                continue
            name=old.name
            copy=old.copy()
            old.user_remap(copy)
            old.use_fake_user=False
            old.name="unused_"+name
            copy.name=name
        bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    data=audit(sc)
    (path.parent.parent/"prepack.json").write_text(json.dumps(data,indent=2,ensure_ascii=False))
    sc.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def verify(sc,path):
    folder=path.parent.parent
    data=audit(sc)
    saved=json.loads((folder/"prepack.json").read_text())
    for a,b in zip(saved["snapshots"],data["snapshots"]):
        import numpy as np
        assert np.allclose(a["camera_world"],b["camera_world"],atol=1.e-6,rtol=0.)
        assert abs(a["lens_mm"]-b["lens_mm"])<1.e-5
        if "visor" in a:
            for k in ("pose_world","sun","visor","helmet","earth","flag","lander","visible","color"):
                assert a[k]==b[k],k
        if "whiteout" in a:
            for k in ("gaps","arm_yaw","shift","hull_z","ignition","whiteout","lights","color"):
                assert a[k]==b[k],k
        if "stages" in a:
            for k in ("stages","hardware","arms","lights","shift"):
                assert a[k]==b[k],k
        if "moon" in a:
            assert a["moon"]["image_sha256"]==b["moon"]["image_sha256"]
            assert abs(a["ocean"]["wave_time"]-b["ocean"]["wave_time"])<1.e-6
            assert np.allclose(a["moon"]["position"],b["moon"]["position"],atol=.0001,rtol=0.)
            assert np.allclose(a["cloud"]["mapping"],b["cloud"]["mapping"])
    assert data["settings"]==saved["settings"]
    assert data["images"]==saved["images"] and data["volumes"]==saved["volumes"]
    with path.open("rb") as f:
        data["sha256"]=hashlib.file_digest(f,"sha256").hexdigest()
    data["bytes"]=path.stat().st_size
    (folder/"pack_audit.json").write_text(json.dumps(data,indent=2,ensure_ascii=False))
    end=data["snapshots"][-1]
    end["previous"]=data["snapshots"][-2]
    if "gold_world" in end:
        from scene7_state import audit as audit_finale
        audit_finale(sc,folder,data,end)
    if "visor" in end:
        from scene6_state import audit as audit_lunar
        audit_lunar(sc,folder,data,end)
    if "whiteout" in end:
        from scene5_state import audit as audit_launch
        audit_launch(sc,folder,data,end)
    if "stages" in end:
        from scene4_state import motion
        motion(end,end["previous"])
        end["packed_sha256"]=data["sha256"]
        prior=json.loads((folder.parent/"scene03/end_state.json").read_text())
        a=data["snapshots"][0]
        assert np.allclose(a["camera_world"],prior["camera_world"],atol=1.e-6,rtol=0.)
        assert a["moon"]["image_sha256"]==prior["moon"]["image_sha256"]
        assert abs(a["ocean"]["wave_time"]-prior["ocean"]["wave_time"])<1.e-6
    (folder/"end_state.json").write_text(json.dumps(end,indent=2,ensure_ascii=False))
    print("VERIFIED",data["sha256"],data["images"],data["volumes"],flush=True)


if __name__=="__main__":
    mode=sys.argv[-1]
    current=Path(bpy.data.filepath)
    if mode=="pack":
        bundle=current.parent/"colab_bundle"
        bundle.mkdir(exist_ok=True)
        pack(bpy.context.scene,bundle/(current.parent.name+".blend"))
    elif mode=="verify":
        verify(bpy.context.scene,current)
    else:
        raise ValueError(mode)
