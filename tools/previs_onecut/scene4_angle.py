"""カメラと独立した手首の骨軸角・前腕ねじれを計測。"""
from pathlib import Path
import json,math,sys
from mathutils import Quaternion,Vector
p=Path(__file__).resolve().parent/"assets/v2_gallery_models/_pipeline_runs/scene04"
i=sys.argv[-1]
d=json.loads((p/f"motion_metrics_iter_{i}.json").read_text())
r=d["frames"]
previous=None
y=Vector((0.,1.,0.))
for a in r[:331]:
    hand,fore=[Quaternion(a["pose"][k]["q"]) for k in ("R_Hand","R_Forearm")]
    a["bend_deg"]=math.degrees((fore@y).angle(hand@y))
    a["twist_deg"]=0.
    if previous:
        transported=(previous@y).rotation_difference(fore@y)@previous
        swing=transported.rotation_difference(fore)
        a["twist_deg"]=math.degrees(2*math.acos(min(1.,abs(swing.normalized().w))))
    previous=fore
summary=dict(max_angle={k:max((a[k],a['frame']) for a in r[:331]) for k in ("bend_deg","twist_deg")},
             hand_min_z={k:min(a["hand_min_z"][k] for a in r[:331]) for k in ("left","right")},
             elbow_sleeve_clearance={k:min(a["sleeve_desk"].get(k,10) for a in r[:331]) for k in ("R_","L_")},
             finger_overlap_frames={k:[a["frame"] for a in r[:331] if a["contact"]["fingers"][k]["triangle_overlaps"]] for k in r[0]["contact"]["fingers"]},
             max_deg_by_bone={k:max((a["pose"][k]["delta_deg"],a["frame"]) for a in r[1:331]) for k in r[0]["pose"]},
             pencil_crop=[a["frame"] for a in r[171:256] if a["subjects"]["pencil"]["clipped"]])
print(summary)
summary["frames"]=[{k:a[k] for k in ("frame","bend_deg","twist_deg")} for a in r[:331]]
(p/f'contact_{i}.json').write_text(json.dumps(summary,indent=2))
