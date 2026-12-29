"""AnimalAnimator.com African Elephant Bull 3 (CC BY 4.0) の走行原動作。
親相対の静止差分は元のバインド基底から標準軸へ戻す。頂点や材質は転用しない。
"""
from pathlib import Path
import json,hashlib,struct
import numpy as np

HERE=Path(__file__).resolve().parent
HOME=HERE.parents[1]
OUT=HOME/'assets/v4_retake_assets/scene02'
REF=OUT/'references'
FPS=30
END=756
GUARD=780
FIRST=405
PERIOD=22.
SPEED=4.52
STRIKE=541
ORDER=['hind.L','fore.L','hind.R','fore.R']
STARTS=[0,7,13,20]
DUTY=[.41,.475,.41,.475]


def save(file,data):
    Path(file).write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,default=lambda v:v.item()))


def sample(a,t):
    k=int(np.floor(t))
    s=t-k
    A,B,C,D=(a[i%26] for i in range(k-1,k+3))
    return B+.5*s*(C-A+s*(2*A-5*B+4*C-D+s*(3*(B-C)+D-A)))


def phase(f):
    return ((f-STRIKE)*26/PERIOD+20)%26


def ease(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)


def timing(i,f):
    u=((f-STRIKE)/PERIOD+(20-STARTS[i])/26)%1
    if u>=1-1.e-10: u=0.
    duty=DUTY[i]
    turn=0 if u<duty else 1
    # 二つの区間の境界で同じ接線長にする。
    length=[duty,1-duty][turn]
    t=(u-duty*turn)/length
    return u,(STARTS[i]+13*(turn+ease(t))+26*length*t*(1-t)*(1-2*t))%26


class Donor:
    def __init__(self):
        file=REF/'african-elephant-bull-rigged-animated.glb'
        raw=file.read_bytes()
        self.sha=hashlib.sha256(raw).hexdigest()
        assert self.sha=='6737c6504a6e3bde75410981f3309e8af42da0fe06fef55a1ccc2fe5ce0c8f60'
        proto=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
        parents={child:i for i,n in enumerate(proto['nodes']) for child in n.get('children',[])}
        data=np.load(REF/'run.npz',allow_pickle=False)
        names=list(data['names'])
        joints=proto['skins'][0]['joints']
        assert [proto['nodes'][i]['name'] for i in joints]==names
        self.index={n.removeprefix('DEF-'):i for i,n in enumerate(names)}
        self.world=data['world']
        self.rest=np.linalg.inv(data['inverse_bind'].astype(float))
        self.pos=self.world[:,:,:3,3]
        self.delta={}
        self.parents={}
        for n,i in self.index.items():
            p=parents[joints[i]]
            if p in joints:
                j=joints.index(p)
                parent=self.world[:,j]
                bind=self.rest[j]
                self.parents[n]=j
            else:
                assert 'translation' not in proto['nodes'][p] and 'rotation' not in proto['nodes'][p]
                parent=bind=np.eye(4)
            local=np.linalg.inv(parent)@self.world[:,i]
            rest=np.linalg.inv(bind)@self.rest[i]
            change=bind@local@np.linalg.inv(rest)@np.linalg.inv(bind)
            U,_,V=np.linalg.svd(change[:,:3,:3])
            self.delta[n]=U@V
        self.means=self.pos[:26].mean(axis=0)
        self.foot=json.loads((REF/'run.json').read_text())['feet']
        self.angles=[]
        for i,leg in enumerate(ORDER):
            a,b,c=('humerus','forearm','manus') if i%2 else ('femur','tibia','pes')
            xyz=self.pos[:,[self.index[name+'.'+leg[-1]] for name in (a,b,c)]]
            d=np.diff(xyz,axis=1)
            angle=np.arctan2(d[:,:,2],-d[:,:,1])
            self.angles.append(angle[:,1]-angle[:,0])

    def offset(self,name,t):
        i=self.index[name]
        return sample(self.pos[:,i],t)-self.means[i]

    def limb(self,i,f):
        u,t=timing(i,f)
        duty=DUTY[i]
        s=max(0.,(u-duty)/(1.-duty))
        gate=16*s*s*(1-s)**2
        source=self.foot[ORDER[i]]
        pts=np.array(source['sole_center_m'])
        low=np.array(source['min_y_m'])
        raw=sample(pts,t)
        # 接地中は一定速の原点移動を逆算する。遊脚中の速度分布は素材の足裏重心から移す。
        a=STARTS[i]
        step=SPEED*PERIOD/FPS
        expected=(sample(pts,a)[2]+sample(pts,a+13)[2])*.5
        x=(.5*duty-u+ease(s))*step
        x+=.41*gate*((raw[2]-expected)*step/3.42-x)
        lift=gate*(.069+max(0,sample(low,t))*.88)
        donor=sample(self.angles[i],t)
        toe=np.deg2rad((14 if i%2 else -10)*gate*(2*s-1))
        return u,t,x,lift,toe,donor

    def audit(self,folder):
        data=dict(names=list(self.index),parents=self.parents,glb_sha256=self.sha,
                  run_sha256=hashlib.sha256((REF/'run.npz').read_bytes()).hexdigest(),
                  world_closure_m=float(np.max(np.abs(self.pos[52]-self.pos[0]))),
                  period_error_m=float(np.max(np.abs(self.pos[26]-self.pos[0]))),
                  velocity_error_m_s=float(np.max(np.abs((self.pos[27]-self.pos[25]-self.pos[1]+self.pos[51])*15))),
                  inverse_bind='run.npz',period=PERIOD,speed=SPEED,duty=DUTY,
                  phase_start={k:(STRIKE+(v-20)*PERIOD/26) for k,v in zip(ORDER,STARTS)})
        save(folder/'donor.json',data)
        np.savez_compressed(folder/'source_pose.npz',local_delta=np.stack(list(self.delta.values()),axis=1),rest=self.rest)
