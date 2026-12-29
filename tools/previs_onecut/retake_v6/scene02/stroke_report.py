"""左足先、肘の通過、速度の谷と母指末節の向きを比較する。"""
import json
from pathlib import Path
import numpy as np
from board import DEST,read
import sys

def evaluate(seq):
    rows={r['frame']:r for r in seq}
    t=np.array([r['frame']for r in seq])
    def val(n):return np.array([r[n]for r in seq])
    lock=(t>=684.375)&(t<=688)
    start=t>=684
    left=np.array([r['foot']['L'] for r in seq])[lock]*1000
    diff=np.linalg.norm(np.diff(left[:,:2],axis=0),axis=1)
    peak=(t>=680)&(t<=688)
    hold=t<=685
    pulse=(t>=684.125)&(t<=688)
    report=dict(foot=dict(xy_step_max_mm=float(diff.max()),range_mm=np.ptp(left,axis=0).tolist(),
        sole_gap_mm=[float(val('sole_gap_mm')[lock].min()),float(val('sole_gap_mm')[lock].max())]),
        peak={key:[float(t[peak][val(key)[peak].argmax()]),float(val(key)[peak].max())] for key in ('shoulder_mps','elbow_mps','hand_mps','grip_mps','lead_mm')},
        grip_increment_min_mps=float(np.diff(val('grip_mps')[pulse]).min()),palm_outward_max=float(val('projected_palm_normal')[hold,0].max()),
        hits=int(val('hits').sum()),forearm_max_deg=float(val('wrist_from_rest_deg')[peak].max()))
    if 'torso' in seq[0]:
        report['speed_at_release']={str(j):dict(grip=rows[j]['grip_mps'],shaft_mid=rows[j]['shaft_mid_mps'])for j in (687.75,687.875,688,688.125,688.25)}
        report['rotation']={}
        for name in ('Waist','Spine02'):
            quats=np.array([r['torso'][name] for r in seq])[peak]
            quats/=np.linalg.norm(quats,axis=1,keepdims=True)
            speed=2*np.degrees(np.arccos(np.clip(abs((quats[1:]*quats[:-1]).sum(axis=1)),0,1)))*240
            report['rotation'][name]=dict(peak_deg_s=float(speed.max()),frame=float(t[peak][speed.argmax()])+.0625)
    if 'opposed' in seq[0]:
        contacts=[r['opposed'] for r in seq if r['frame']<=685]
        report.update(tip_hits=sum(r['opposed']['tip_hits']for r in seq))
        if all('angle_deg'in q for q in contacts):
            def span(values):return min(values),max(values)
            report['release_pad_distances_mm']={str(k):{p:rows[k]['opposed'][p]['distance_mm']for p in ('thumb','opposed_index')} for k in (687,687.125,687.25,687.5,687.875,688,688.125,690)}
            report['thumb_index']=dict(degrees=span([q['angle_deg']for q in contacts]),
                thumb_mm=span([q['thumb']['distance_mm']for q in contacts]),index_mm=span([q['opposed_index']['distance_mm']for q in contacts]))
    return report

def main(source,full=False):
    data=read(DEST/source)
    report=evaluate(data)
    print(json.dumps(report,indent=1))
    if full:
        for r in data:
            t=r['frame']
            if 679<=t<=688 and t%.5==0:
                print(f"{t:.1f}",*[round(r[k],2)for k in ('elbow_mps','hand_mps','grip_mps')],*[round(x*1000)for x in r['elbow_local']],round(r['lead_mm']),round(r['elbow_deg']),round(r['wrist_from_rest_deg']))
    if source.endswith('/grip.json'):
        out=DEST/source.split('/')[0]/'qa'
        out.mkdir(exist_ok=True)
        (out/'stroke.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':main(*sys.argv[1:])
