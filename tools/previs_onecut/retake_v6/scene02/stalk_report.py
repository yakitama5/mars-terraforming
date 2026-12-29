"""stalk.json の最高点、軸先、地表の高さを別々に再計算する。Blender は使用しない。"""
from bedding import BASE,EARTH,read,relax,support,clearance,ground,SCALE
import numpy as np,json,hashlib


def main(take='oat09'):
    out=BASE/take
    data=read(out/'stalk.json')
    ref=read(BASE/'branch02/root-3694-121.json')
    observed=read(BASE/'branch03/measured.json')
    assert hashlib.sha256((out/'bedding.py').read_bytes()).hexdigest()==read(BASE/'branch03/support.json')['solver']
    root=np.array(ref['root'])
    assert np.linalg.norm(root-data['position'])<1e-5
    xyz=np.load(EARTH/'stem.npz')['xyz']*SCALE
    rest=support(xyz,root,ref['azimuth'])
    rows={r['frame']:r for r in ref['rows']}
    measured={r['frame']:r for r in observed['rows']}
    results=[]
    for line in data['rows']:
        t=line['frame']
        if not 542<=t<=543:continue
        p=relax(xyz,root,ref['azimuth'],rows[t]['curve'],t,rest)
        i=int(p[:,2].argmax())
        axis=p[282:288].mean(0,keepdims=True)+root
        info=dict(frame=t,max_vertex=i,part='stem' if i<288 else 'spikelet',spikelet=(i-288)//183 if i>=288 else None,
                  top_from_root_mm=float(p[i,2]*1000),top_above_ground_mm=float(clearance(p[[i]]+root)[0]*1000),
                  stalk_tip_z_mm=line['tip_z']*1000,axis_from_root_mm=float((axis[0,2]-root[2])*1000),
                  terrain_at_axis_from_root_mm=float((ground(axis)[0]-root[2])*1000),
                  axis_above_ground_mm=float(clearance(axis)[0]*1000),actual_axis_gap_mm=measured[t]['tip_mm'],
                  min_spikelet_gap_mm=measured[t]['ear_mm'][0])
        info['max_error_mm']=abs(info['stalk_tip_z_mm']-info['top_from_root_mm'])
        info['tip_error_mm']=abs(info['axis_above_ground_mm']-info['actual_axis_gap_mm'])
        results.append(info)
    assert len(results)==9 and max(max(r['max_error_mm'],r['tip_error_mm'])for r in results)<.01
    (out/'qa').mkdir(exist_ok=True)
    (out/'qa/stalk-height.json').write_text(json.dumps(results,indent=2))
    print(results[-1],max(r['max_error_mm']for r in results),max(r['tip_error_mm']for r in results))


if __name__=='__main__':main()
