"""鼻・前脚の間を抜け、脚の進む方向に草が折れる。根の踏圧と節の慣性を分ける。"""
import sys,json,math
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import numpy as np
from flex import SCALE,bent

BASE=HERE.parents[1]/'assets/v6_retake_assets/scene02'
EARTH=BASE/'branch01'
SOURCE=BASE/'oat07'
GOAL=np.array([67,92,87,88,93],float)
WIND=np.array([40,49,45,36,30],float)


def read(path):return json.loads(path.read_text())


def ground(xyz):
    # ステージ -40.5度の鉛直軸周りの回転を戻す。谷の中心の起伏だけを使う。
    a=math.radians(40.5)
    x=xyz[:,0]*math.cos(a)-xyz[:,1]*math.sin(a)
    y=xyz[:,0]*math.sin(a)+xyz[:,1]*math.cos(a)
    return -24+.038*np.sin(x*.33+y*.21)+.031*np.cos(y*.48-x*.19)


def ease(t):
    x=np.clip(t,0,1)
    return x**3*(10+x*(6*x-15))


def driven(v):
    # 曲げの波は下から上に伝わる。
    return WIND*ease((v-np.array([0.,.03,.08,.17,.23]))/.77)


def profile(v,t):
    sweep=driven(v)
    phase=np.array([0.,.11,.31,.48,.64])
    heat=ease((t-541-phase)/np.array([1.,1.08,1.21,1.34,1.36]))
    return sweep+(GOAL-sweep)*heat


def root_at(points):
    return np.array([*points[:2],float(ground(np.array([points]))[0])-.015])


def pose(base,root,az,angles):
    p=bent(base,az,angles)
    # 地面に届いた籾・芒は接平面の上に収める。根の初めの45mmは土に埋まる。
    floor=ground(root+p)-root[2]+.001
    p[:,2]+=np.maximum(floor-p[:,2],0)*ease((base[:,2]-.021)/.026)
    return p


def body(path):
    from mathutils.bvhtree import BVHTree
    a=np.load(path)
    return BVHTree.FromPolygons(a['xyz'].tolist(),a['faces'].tolist(),all_triangles=True),a['wind']


def evaluate(data,idx,az):
    from mathutils.bvhtree import BVHTree
    main,old,faces,pts,cams,trees=data
    root=root_at(pts[idx])
    trace=[]
    onset=None
    drive=0.
    for stamp,(tree,breeze) in trees.items():
        t=stamp/8
        wind=np.zeros_like(main)
        wind[:,:2]=(main[:,2:]/(.62*SCALE[2]))**2*breeze*SCALE[:2]*(1-ease(t-541))
        def pos(v):return pose(main,root,az,profile(v,t))+wind
        def hits(p):return len(tree.overlap(BVHTree.FromPolygons((p+root-old).tolist(),faces,all_triangles=True)))
        # 接触した標本でのみ衝撃を与える。それまで茎は風以外で動かない。
        incoming=drive
        if onset is not None:incoming=max(drive,min(1.,.21+.79*(t-onset)/2.36))
        p=pos(incoming)
        before=hits(p)
        drive=incoming
        remaining=before
        if before and onset is None:onset=t
        while remaining and drive<1.:
            drive=min(1.,drive+.0125)
            p=pos(drive)
            remaining=hits(p)
        if remaining:return None
        curve=profile(drive,t)
        m=cams[stamp]
        cam=(p+root-m[:3,3])@m[:3,:3]
        pix=np.array([427.,240.])+cam[:,:2]/(-cam[:,2:])*24.6*854/36*np.array([1,-1])
        bnd=np.percentile(pix[288:],[.3,99.7],axis=0)
        frac=np.mean(np.all((pix[288:]>=0)&(pix[288:]<np.array([854,480])),axis=1))
        trace.append(dict(frame=t,before=before,hits=remaining,contact_increment_deg=(drive-incoming)*45.,
              branch_deg=driven(drive)[2],pressure=.55*ease(2*(t-541))+.45*ease(2*(t-541.5)),
              bend_deg=curve[2],curve=curve.tolist(),incoming=incoming,impulse=drive-incoming,drive=drive,
              ear_gap_mm=1000*float(np.min((p[:,2]+root[2]-ground(root+p))[288:])),
              bounds=bnd.tolist(),pixel=pix[282:288].mean(0).tolist(),in_frame=float(frac),max_z=float(p[:,2].max())))
    if not onset or onset>=541:return None
    m={r['frame']:r for r in trace}
    key=[m[t]['pixel'] for t in (538,539,540,541,542,543)]
    speeds=[float(np.linalg.norm(np.subtract(m[t+.25]['pixel'],m[t-.25]['pixel']))) for t in (539,540,541,542)]
    score=sum(((x-u)/75)**2+((y-v)/80)**2 for (x,y),(u,v)in zip(key,[(402,132),(321,162),(238,192),(180,220),(138,303),(122,387)]))
    if idx==3707:score+=2.5  # F451の投影高が約34.8%
    score+=15*sum(max(0.,1.-m[t]['in_frame'])for t in (542,543))
    score+=sum(max(0,10-v)*.24 for v in speeds)
    return dict(score=score,onset=onset,azimuth=az,triangle=idx,root=root.tolist(),key=key,
                shutter_px=speeds,rows=trace)


def search():
    import hashlib
    dest=BASE/'branch02'
    dest.mkdir(exist_ok=True)
    source=hashlib.sha256()
    for item in [Path(__file__),HERE/'flex.py',SOURCE/'trajectory.json',SOURCE/'foot.json',*sorted(EARTH.glob('*.npz'))]:
        source.update(item.read_bytes())
    digest=source.hexdigest()
    receipt=dest/'hashes.json'
    if receipt.exists():
        check=read(receipt)
        if digest==check['inputs'] and all(hashlib.sha256((dest/k).read_bytes()).hexdigest()==v for k,v in check['files'].items()):
            print('VERIFIED',read(dest/'rank.json')[0],flush=True)
            return
    stem=np.load(EARTH/'stem.npz')
    footprint=read(SOURCE/'foot.json')['projected']
    pts=np.array(footprint['points'])[footprint['faces']].mean(1)
    tr=read(SOURCE/'trajectory.json')['rows']
    from mathutils import Quaternion
    cams={}
    for r in tr:
        if not 536<=r['frame']<=543:continue
        m=np.array(Quaternion(r['quaternion']).to_matrix().to_4x4())
        m[:3,3]=r['position']
        cams[round(r['frame']*8)]=m
    trees={k:body(EARTH/f'{k}.npz')for k in cams}
    data=stem['xyz']*SCALE,stem['root'],stem['faces'].tolist(),pts,cams,trees
    dest=BASE/'branch02'
    dest.mkdir(exist_ok=True)
    scores=[]
    for idx in [3681,3694,3670,3707]:
        for az in [121,129,138]:
            trial=evaluate(data,idx,az)
            if trial is None:
                print('blocked',idx,az,flush=True)
                continue
            name=f'root-{idx}-{az}.json'
            (dest/name).write_text(json.dumps(trial,indent=2))
            scores.append((trial['score'],name))
            print('FIT',idx,az,round(trial['score'],2),np.round(trial['key']).astype(int).tolist(),
                  np.round(trial['shutter_px']).astype(int).tolist(),flush=True)
    (dest/'rank.json').write_text(json.dumps(sorted(scores)))
    assert scores
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in dest.glob('*.json')if p!=receipt}
    receipt.write_text(json.dumps(dict(inputs=digest,files=hashes),indent=2))


if __name__=='__main__':search()
