"""投擲の支点、投影、離手の前後を比較。"""
import json,sys,math
import numpy as np
from board import DEST,read


def inspect(seq,transforms):
    frame={r['frame']:r for r in seq}
    t=lambda a,b:[r for r in seq if a<=r['frame']<=b]
    def project(r):
        c=transforms[r['frame']]
        w,x,y,z=np.array(c['quaternion'])/np.linalg.norm(c['quaternion'])
        rot=np.array(((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)),
                      (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)),
                      (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y))))
        pts=np.array([r[k]for k in ('shoulder','elbow','hand','grip')])
        local=(pts-np.array(c['position']))@rot
        return np.array([427,240])+local[:,:2]/(-local[:,2:])*854*c['lens']/36*np.array([1,-1])
    arm={}
    for n in (672,680,684,685,686,687,687.875,688,688.125,688.25,688.375,689):
        r=frame[n]
        p=project(r)
        arm[n]=dict(extension_mm=round(-r['hand_local'][1]*1000,2),elbow_deg=round(r['elbow_deg'],1),
            upper_px=round(np.linalg.norm(p[1]-p[0]),1),z_mm=round(r['elbow'][2]*1000,1),
            wrist_deg=round(r['wrist_from_rest_deg'],1),elbow_px=np.round(p[1],1).tolist(),
            grip_px=np.round(p[3],1).tolist(),speed=round(r['grip_mps'],2))
    z=np.array([r['elbow'][2]*1000 for r in t(687.25,689.25)])
    speed=np.array([r['grip_mps']for r in t(684.25,688)])
    fwd=np.array([r['elbow_local'][1]*1000 for r in t(686,689.875)])
    return dict(arm=arm,hits=sum(r['hits'] for r in seq),tip_hits=sum(r['opposed']['tip_hits']for r in seq),
        slip_mm=max(r['slip_mm']for r in t(586,688)),dg_min=np.diff(speed).min(),
        dz_max=np.diff(z).max(),rise_mm=1e3*(frame[688.25]['elbow'][2]-frame[687.875]['elbow'][2]),
        advance_min=np.diff(fwd).min(),
        peaks={tag:max((r[tag+'_mps'],r['frame'])for r in t(683,688))for tag in ('shoulder','elbow','hand','grip')})


def check(after):
    transforms={r['frame']:r for r in read(DEST/'cast03/trajectory.json')['rows']}
    rows={name:inspect(read(DEST/name/'grip.json'),transforms)for name in ['cast03',after]}
    qa=DEST/after/'qa'
    qa.mkdir(exist_ok=True)
    (qa/'transfer.json').write_text(json.dumps(rows,indent=1))
    for name,d in rows.items():
        arm=d.pop('arm')
        print(name,d)
        print('F680',arm[680])
        print('F685',arm[685])
        print('Z',[(n,r['z_mm'],r['elbow_px'][1])for n,r in arm.items()if n>=687])


if __name__=='__main__':check(sys.argv[1])
