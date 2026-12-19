"""本番シーンをパック、別のBlender起動で再読込・照合する。"""
import hashlib
import json
from pathlib import Path
import sys

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def state(sc, frame):
    sc.frame_set(frame)
    cam=sc.camera
    dof=cam.data.dof
    result=dict(frame=frame,fps=sc.render.fps,camera_world=[list(r) for r in cam.matrix_world],
                lens_mm=cam.data.lens,sensor_mm=cam.data.sensor_width,
                color=[sc.view_settings.view_transform,sc.view_settings.look,sc.view_settings.exposure],
                dof=dict(active=dof.use_dof,distance=dof.focus_distance,fstop=dof.aperture_fstop),
                shutter=sc.render.motion_blur_shutter)
    if sc.objects.get("Woolly Mammoth"):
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
    if external:
        raise ValueError(external)
    volumes={}
    for volume in bpy.data.volumes:
        if not volume.packed_file or not volume.grids.load() or "density" not in volume.grids:
            raise ValueError(volume.name)
        volumes[volume.name]=volume.packed_file.size
    return dict(volumes=volumes,images=sum(bool(i.packed_file) for i in bpy.data.images),
                external=external,frames=sc.frame_end,
                snapshots=[state(sc,f) for f in (1,sc.frame_end-1,sc.frame_end)])


def pack(sc,path):
    sc.frame_set(1)
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.028
    sc.cycles.adaptive_min_samples=8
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
    assert data["images"]==saved["images"] and data["volumes"]==saved["volumes"]
    with path.open("rb") as f:
        data["sha256"]=hashlib.file_digest(f,"sha256").hexdigest()
    data["bytes"]=path.stat().st_size
    (folder/"pack_audit.json").write_text(json.dumps(data,indent=2,ensure_ascii=False))
    end=data["snapshots"][-1]
    end["previous"]=data["snapshots"][-2]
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
