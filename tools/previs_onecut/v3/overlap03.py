"""承認した最終露光と、延長した追走の同じ時刻を各追跡点で重ねる。"""
import json
import numpy as np
from run_exit import markers,measure


def read(root,name):
    return json.loads((root/(name+'.json')).read_text())


def verify(root,state,folder):
    expected=state['running_exit']
    times=expected['sample_times']
    actors=read(root,'camera')
    poses={r['frame']:r for r in actors['rows']+read(root,'subframes') if r['frame'] in times}
    limbs={r['frame']:r for r in read(root,'limbs') if r['frame'] in times}
    found=measure(*[markers(poses[t],limbs[t]) for t in times],dt=.25/30)
    errors=[]
    deviations={}
    if found.keys()!=expected['markers'].keys() or len(found)!=85:
        raise ValueError('追走の追跡点が一致しない')
    for key,limit in [('open_m',.0001),('position_m',.0001),('close_m',.0001),('velocity_m_s',.01)]:
        diffs={name:float(np.linalg.norm(np.subtract(item[key],expected['markers'][name][key])))
               for name,item in found.items()}
        deviations[key]=max((v,k) for k,v in diffs.items())
        errors.extend((key,k,v) for k,v in diffs.items() if not np.isfinite(v) or v>limit)
    if actors['hits'] or actors['axial_mm']>.1 or actors['wrist_mm']>.1:
        errors.append(('grip',actors['hits'][:5]))
    extension=read(root,'column_check')
    if extension['verdict']!='PASS' or extension['errors']:
        errors.append('柱状脚の条件未達')
    result=dict(markers=len(found),times=times,worst=deviations,errors=errors,
                wrist_mm=actors['wrist_mm'],shaft_tests=actors['shaft_tests'],
                grip_tests=actors['grip_tests'],angle_height=extension['verdict'])
    if (folder/'field_exit.json').exists():
        field=read(folder,'field_exit')
        ref=state['field_evaluated']
        for k in ('times','clocks','shutter','grass_seed','dust_seed'):
            if field[k]!=ref[k]:
                errors.append(('草と砂塵',k))
        result.update(clocks=len(field['clocks']),plumes=len(field['shutter'][1]['dust']))
    else:
        errors.append('草と砂塵の照合記録がない')
    support=read(root,'soil_contacts')['summary']
    result['supports']=support
    if support['verdict']!='PASS' or support['worst_slide']['center_range_mm']>=.044:
        errors.append('接地点の滑り')
    result.update(verdict='FAIL' if errors else 'PASS')
    (folder/'overlap.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    if errors:
        raise ValueError(errors[:5])
    return result
