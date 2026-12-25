"""Scene05冒頭用の発射場・機体・可動部の配置と時刻。"""
import bpy,math
from mathutils import Vector

def pad_state(sc):
    objects=sc.objects
    cam=sc.camera
    def transform(o):
        return dict(parent=o.parent.name if o.parent else None,world=[list(row) for row in o.matrix_world],
                    position=list(o.matrix_world.translation),local=list(o.location),
                    rotation_wxyz=list(o.matrix_world.to_quaternion()),scale=list(o.scale),hidden=o.hide_render)
    stages={}
    for i,(low,high) in enumerate([(0.,42.),(42.,82.8),(82.8,110.54)],1):
        o=objects[f"Saturn stage {i}"]
        z=o.matrix_world.translation.z
        stages[o.name]=dict(**transform(o),base_z=z+low,top_z=z+high,assembly_translation=[0.,0.,-o.location.z],
                            children={c.name:transform(c) for c in o.children})
    arms={o.name:dict(**transform(o),yaw_rad=o.rotation_euler.z,children={c.name:transform(c) for c in o.children})
          for o in objects if o.name.startswith("Swing arm ")}
    hardware={o.name:transform(o) for o in objects if o.name.startswith(("p1_","Pad_Clamp_")) and o.type=="EMPTY"}
    lights={o.name:dict(**transform(o),energy=o.data.energy,color=list(o.data.color),angle=o.data.angle)
            for o in objects if o.type=="LIGHT" and not o.hide_render and o.data.type=="SUN"}
    return dict(camera_quaternion_wxyz=list(cam.matrix_world.to_quaternion()),
                camera_position=list(cam.matrix_world.translation),shift=[cam.data.shift_x,cam.data.shift_y],
                clip=[cam.data.clip_start,cam.data.clip_end],camera_name=cam.name,world_name=sc.world.name,
                rocket=transform(objects["S04_SaturnV_Hero"]),stages=stages,arms=arms,hardware=hardware,
                tower=transform(objects["Tower mirror"]),pad=transform(objects["Launchpad_Root"]),
                lights=lights,assembly_gaps_m=[stages[f"Saturn stage {i+1}"]["base_z"]-stages[f"Saturn stage {i}"]["top_z"] for i in (1,2)],
                continuity="Scene05のf1はf432、f0はf431。Launchpad_Root と全子孫、World、Pad_Sun_*、カメラを一緒に継ぐ。灯りは非親子。第1段を固定し第2段は局所Z4→0、第3段は8→0へ下ろす。段間部品も親ごと動かす。塔の鏡像スケールと支持腕の格納角を保持し、上昇時は機体ルートを動かす。アニメーションの評価時刻は前作終端基準で更新する。")

def motion(end,prior):
    from mathutils import Quaternion
    def rate(a,b):
        return list((Vector(a)-Vector(b))*24)
    end["rates"]=dict(camera_mps=rate(end["camera_position"],prior["camera_position"]),
        camera_local_step_wxyz=list(Quaternion(prior["camera_quaternion_wxyz"]).rotation_difference(Quaternion(end["camera_quaternion_wxyz"]))),
        lens_mm_s=(end["lens_mm"]-prior["lens_mm"])*24,shift_s=rate(end["shift"],prior["shift"]),
        stage_mps={k:rate(v["position"],prior["stages"][k]["position"]) for k,v in end["stages"].items()},
        arm_rad_s={k:(v["yaw_rad"]-prior["arms"][k]["yaw_rad"])*24 for k,v in end["arms"].items()})
    assert max(abs(v-4.) for v in end["assembly_gaps_m"])<.0001
    assert all(abs(v["yaw_rad"]+.86)<.0001 for v in end["arms"].values())
    assert all(not o["hidden"] for v in end["stages"].values() for o in v["children"].values())
