"""Scene05の白煙を介したScene06開始のための終端記録。"""
import json
from mathutils import Vector
import numpy as np


def state(sc):
    obj=sc.objects
    cam=sc.camera
    plume=obj['Whiteout']
    tree=plume.data.materials[0].node_tree
    pv=tree.nodes.get('Principled Volume')
    density=pv.inputs['Density'].links[0].from_node.inputs[1].default_value
    drift=next(n for n in tree.nodes if n.type=='VECT_MATH' and n.operation=='ADD')
    glow=sc.compositing_node_group.nodes.get('Glare')
    return dict(
        camera_position=list(cam.matrix_world.translation),
        camera_quaternion_wxyz=list(cam.matrix_world.to_quaternion()),shift=[cam.data.shift_x,cam.data.shift_y],
        clip=[cam.data.clip_start,cam.data.clip_end],world_name=sc.world.name,
        hull_z=obj['S04_SaturnV_Hero'].matrix_world.translation.z,
        gaps=[obj[f'Saturn stage {i+1}'].location.z-obj[f'Saturn stage {i}'].location.z for i in (1,2)],
        arm_yaw={o.name:o.rotation_euler.z for o in sc.objects if o.name.startswith('Swing arm ')},
        ignition=[not obj[f'Exhaust {i}'].hide_render for i in range(5)],
        whiteout=dict(hidden=plume.hide_render,position=list(plume.matrix_world.translation),scale=list(plume.scale),
                      noise_offset=list(drift.inputs[1].default_value),density_gain=density,
                      exposure=sc.view_settings.exposure,glare_strength=glow.inputs['Strength'].default_value),
        lights={o.name:dict(energy=o.data.energy,color=list(o.data.color)) for o in sc.objects if o.name.startswith('Pad_Sun_')},
    )


def audit(sc,folder,data,end):
    start=data['snapshots'][0]
    prev=json.loads((folder.parent/'scene04/end_state.json').read_text())
    assert np.allclose(start['camera_world'],prev['camera_world'],atol=1e-6,rtol=0.)
    assert start['gaps']==[4.,4.] and start['shift']==prev['shift']
    assert not any(start['ignition']) and start['whiteout']['hidden']
    assert end['frame']==288 and end['gaps']==[0.,0.] and all(end['ignition'])
    assert end['whiteout']['exposure']>=8.99 and not end['whiteout']['hidden']
    assert end['whiteout']['density_gain']>.39
    assert sc.render.use_motion_blur and sc.render.use_compositing and sc.cycles.volume_bounces>=8
    assert sc.cycles.volume_step_rate<=.35 and sc.cycles.max_bounces>=10
    before=end['previous']
    end['rates']=dict(camera_mps=list((Vector(end['camera_position'])-Vector(before['camera_position']))*24),
                      rocket_mps=(end['hull_z']-before['hull_z'])*24)
    stats=json.loads((folder/'audit_4.json').read_text())['white']
    for row in (end,before):
        row['preview_eevee_rgb']=stats[str(row['frame'])]
        assert row['preview_eevee_rgb']['minimum']>=254
    end['packed_sha256']=data['sha256']
    end['continuity']='Scene06の冒頭は同じ白で開始。轟音を切って無音へ移り、画面右下から月面を現す。カメラは天頂向きで停止。RGBはEEVEE試写の測定値で本番回収後に再照合する。'
    end['motion_cache']=[]
    end['markers']={m.name:m.frame for m in sc.timeline_markers}
