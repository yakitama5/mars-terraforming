"""V7と同じ手・袖・製図用具を変形後のメッシュで照合し、距離の分布を測る。"""
from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
OUT = BASE / 'assets/v8_retake_assets/workshop'
OLD = BASE / 'assets/v7_retake_assets/workshop'
RIG = BASE / 'retake_v7/workshop'
sys.path[:0] = [str(RIG/'cloth'),str(RIG),str(RIG/'cradle')]
from scan import inspect_rig, np, head, pose, skin_bounce, fingers
import soft_light


def depth_report(env):
    shot = env.shot
    head.install(shot)
    pose.apply(shot)
    skin_bounce.install(shot)
    soft_light.install(shot)
    env.at(120)
    regions = {
        'profile': (env.tag=='Head') & (fingers.read(env.body.evaluated_get(
            shot.office.depsgraph).data, 'S04_HairZone') < .16),
        'chin_finger': env.tag=='L_Index2',
        'grip': env.tag=='R_Index3',
        'sleeve': env.tag=='L_Upperarm',
        'hair': env.tag=='Head',
    }
    tools = fingers.subjects(env.sc)
    parts = dict(body=env.body,**tools,bulb=env.sc.objects['WS_Lamp_GlowingBulb'],
                 desk=env.sc.objects['WS_Desk_Top'],sheet=env.sc.objects['WS_Blueprint_Sheet'])
    rows=[]
    for f in range(45,410):
        env.at(f)
        root = OLD/'Cloth02' if f<=177 else inspect_rig.REF
        src = json.loads((root/f'frames/{f:04}.json').read_text())
        c = src['camera']
        view = np.linalg.inv(c['camera_world'])
        rec = dict(F=f, G=f+1384, lens=c['lens_mm'], focus=c['focus_m'], fstop=c['fstop'])
        for name, obj in parts.items():
            if obj.name not in shot.office.objects:
                continue
            ev = obj.evaluated_get(shot.office.depsgraph)
            raw = fingers.read(ev.data, 'position')
            matrix = np.array(ev.matrix_world)
            expected = src.get('knuckle40',{}).get('sha256',{}).get(name)
            if expected:
                assert hashlib.sha256(raw.tobytes()+matrix.tobytes()).hexdigest()==expected,(f,name)
            m = view@matrix
            distance = -(raw@m[2,:3]+m[2,3])
            if name=='body':
                for label,mask in regions.items():
                    rec[label] = np.percentile(distance[mask],(5,50,95)).tolist()
            else:
                rec[name] = np.percentile(distance,(0,50,100)).tolist()
                if name=='pen':
                    # 芯先は紙に最も近い点。筆記中の被写体距離と投影を残す。
                    index = (raw@matrix[2,:3]).argmin()
                    q = m @ np.r_[raw[index],1.]
                    p = 640*c['projection'][0][0]
                    rec['lead'] = [640.-q[0]*p/q[2],360.+q[1]*p/q[2],-q[2]]
        rows.append(rec)
        if f%30==0:
            print('MEASURED',f,rec.get('lead'),flush=True)
    (OUT/'depth.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    inspect_rig.OUT = OUT
    inspect_rig.assemble(depth_report)
