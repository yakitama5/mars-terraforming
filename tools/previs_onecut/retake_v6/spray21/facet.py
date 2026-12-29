"""台上の散水膜の露光形状を既存の鋼材三角形に対して検査する。CPU専用。"""
import ast
from collections import Counter
import ctypes as ct
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from clearance_bake import HERE, ROOT, STEEL, OUT, Supports, steel_native
import ribbon

V3 = HERE.parents[1]/'v3'
SOURCE = HERE.parent/'scene05'
MASTER = ROOT/'masterV6_01'
PORTS = (4,6)


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_fan():
    # 描画 API を実行しない。Flood の数式、メッシュ添字、時刻の関数だけを原板から読む。
    scope = {'np': np}
    def extract(path, name):
        return next(n for n in ast.parse(path.read_text()).body if getattr(n, 'name', None)==name)
    def run(nodes):
        exec(compile(ast.Module(body=nodes, type_ignores=[]), 'flood_math', 'exec'), scope)

    src = V3/'spray.py'
    fan = extract(src, 'Flood')
    init, mesh = [next(n for n in fan.body if getattr(n,'name',None)==name)
                  for name in ('__init__','mesh')]
    def offset(name):
        return next(i for i,n in enumerate(init.body) if ast.unparse(n).startswith(name+' ='))
    init.body = init.body[offset('self.source'):offset('me')]
    init.body += [ast.copy_location(ast.parse('self.quads = faces').body[0], init.body[-1])]
    fan.body=[init,mesh]
    outlets = next(n for n in ast.parse(src.read_text()).body
                   if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='OUTLETS')
    run([outlets, extract(src,'value_noise'), extract(V3/'flight.py','curve'),
         extract(SOURCE/'scud.py','pulse'), extract(SOURCE/'drizzle.py','pressure'), fan])
    scope['wet'] = scope['pressure']
    obj=scope['Flood'](None,None)
    assert np.array_equal(scope['OUTLETS'], np.load(STEEL/'ports.npy'))
    assert obj.quads.shape==(31200,4)
    return obj


def sample(f,fan):
    p,v,c = ribbon.expose(f,fan)
    # spray.stream は位置と位置＋1コマ分の二枚を単精度で保存する。
    start = p.astype('f').astype('d')
    speed = (p+v/30.).astype('f').astype('d')-start
    return start,speed,c.astype('f').astype('d')


def build():
    code = steel_native.ENGINE.split('struct Track{')[0] + (HERE/'clearance.cpp').read_text().split('// 1=')[0]
    code += (HERE/'facet.cpp').read_text()
    path = OUT/'facet.dylib'
    subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib','-x','c++','-','-o',str(path)],
                   text=True,input=code,check=True)
    lib=ct.CDLL(str(path))
    lib.setup.argtypes=[ct.c_char_p]
    lib.pose.argtypes=[ct.c_int,ct.c_void_p,ct.c_double]
    lib.examine.argtypes=[ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p]
    lib.setup.restype=lib.pose.restype=lib.examine.restype=None
    lib.setup(bytes(STEEL))
    return lib


def triangles(fan):
    quads = fan.quads.reshape(10,3120,4)[list(PORTS)].reshape(-1,4)
    return np.ascontiguousarray(quads[:,[[0,1,2],[0,2,3],[0,1,3],[1,2,3]]].reshape(-1,3),dtype='i')


def check(lib, f, ids, p,v,c):
    data=np.ascontiguousarray(np.column_stack([p,v,c]),dtype='d')
    out=np.zeros((len(ids),7,9),'d')
    lib.examine(f,len(ids),data.ctypes.data,ids.ctypes.data,out.ctypes.data)
    return out


class Camera:
    def __init__(self):
        rail=read(ROOT/'previewJet15R/qa/rail.json')
        assert sha(MASTER/'keys.json')==rail['camera']
        self.origin=np.array(rail['pad_origin'])
        a=np.deg2rad(153.)
        self.rot=np.array([[np.cos(a),np.sin(a),0.],[-np.sin(a),np.cos(a),0.],[0.,0.,1.]])
        k=read(MASTER/'keys.json')
        self.lens=np.array(k['lens[0]'])
        self.keys=np.array([k[f'{name}[{i}]'] for name,num in [('location',3),('rotation_quaternion',4)]
                            for i in range(num)])
        assert np.all(self.keys[:,:,0]==self.lens[:,0])

    def project(self,frame,t,pts):
        def col(data):
            return np.interp(frame+t,data[:,0],data[:,1])
        xyz=np.column_stack([col(q) for q in self.keys[:3]])
        quat=np.column_stack([col(q) for q in self.keys[3:]])
        w,x,y,z=(quat/np.linalg.norm(quat,axis=1,keepdims=True)).T
        # カメラの逆回転。1/8コマ間隔の既存キーをそのまま補間。
        vector=pts@self.rot+self.origin-xyz
        axis=np.column_stack([-x,-y,-z])
        cross=2.*np.cross(axis,vector)
        pos=vector+cross*w[:,None]+np.cross(axis,cross)
        lens=col(self.lens)*1280./36.
        xy=[640.,360.]+pos[:,:2]/pos[:,2:3]*np.column_stack([-lens,lens])
        return xy,(pos[:,2]<-.035)&((xy>=0)&(xy<[1280,720])).all(axis=1)


CHANNELS=('steel','ship','own_nozzle','other_nozzles','supply','deck','arms')


def control(lib,arms,ids,fan,camera):
    # 修正前の流線を同じシャッターで測り、配管横断の見落としがないか照合する。
    def raw(t):
        return ribbon.flow.sheet(t,fan.mesh(t+97.))
    controls=[]
    for f in range(97,111):
        p,c=raw(f)
        delta=raw(f+.5)[0]-raw(f-.5)[0]
        start=p.astype('f').astype('d')
        speed=(p+delta).astype('f').astype('d')-start
        arms.update(lib,f)
        out=check(lib,f,ids,start,speed,c.astype('f'))
        i=np.flatnonzero((out[:,4,0]==2)&(out[:,4,1]==95)&(ids[:,0]//3267==6))
        if not len(i):
            continue
        hits=out[i,4]
        xy,inside=camera.project(f,hits[:,4],hits[:,6:])
        controls.append(dict(frame=f,port=6,part=95,triangles=len(i),in_frame=int(inside.sum()),
                             quad_indices=sorted(set((i//4%3120).tolist())),
                             coverage=[hits[:,5].min(),hits[:,5].max()],
                             pixel_bounds=[xy.min(0).tolist(),xy.max(0).tolist()]))
    assert [r['frame'] for r in controls]==list(range(98,106))
    return controls


def scan():
    fan=make_fan()
    ids=triangles(fan)
    lib=build()
    arms=Supports()
    camera=Camera()
    controls=control(lib,arms,ids,fan,camera)
    # 支持腕は鉛直軸回りの回転。摺動部の最低点を全時刻について独立に求める。
    assert all((b[2,:2]==0).all() and b[2,2]>0 for _,_,b,_,_ in arms.arms)
    floor=min((v[:,2].min()+s.min())*b[2,2]+b[2,3] for v,_,b,_,s in arms.arms)
    excluded=[]
    totals=Counter()
    frames={}
    low=np.full(3,np.inf)
    high=-low
    records=[]
    support=read(STEEL/'geometry.json')
    height=np.load(STEEL/'height.npy')
    for f in range(88,411):
        p,v,c=sample(f,fan)
        old=fan.mesh(f+97.)
        dv=fan.mesh(f+97.5)-fan.mesh(f+96.5)
        start=old.astype('f').astype('d')
        speed=(old+dv).astype('f').astype('d')-start
        same=((start==p)&(speed==v)).all(axis=1)[ids].all(axis=1)
        arms.update(lib,f)
        out=check(lib,f,ids,p,v,c)
        # 線形露光における面の極値は、区間両端の三頂点から得られる。
        lo=(p-.25*abs(v))[ids].min(axis=1)
        hi=(p+.25*abs(v))[ids].max(axis=1)
        low=np.minimum(low,lo.min(axis=0))
        high=np.maximum(high,hi.max(axis=0))
        rejected=(out[:,6,0]!=0)&(hi[:,2]<floor-1.e-5)
        if rejected.any():
            assert (out[rejected,6,0]<0).all()
            excluded.append(dict(frame=f,count=int(rejected.sum()),max_z=hi[rejected,2].max(),
                                 clearance_m=floor-hi[rejected,2].max()))
            out[rejected,6,:]=0.
        rows,ch=np.where(out[:,:,0]!=0)
        hits=out[rows,ch]
        active=(c[ids].max(1)>0)
        def area(t):
            a,b,d=(p+v*t)[ids].transpose(1,0,2)
            return np.linalg.norm(np.cross(b-a,d-a),axis=1)*.5
        # 法線は時間の二次式。異なる3時刻ですべてゼロの面だけ露光中ずっと縮退する。
        flat=np.maximum.reduce([area(t) for t in (-.25,0.,.25)])==0.
        times=hits[:,4]
        coords=hits[:,6:].copy()
        ship=ch==1
        coords[ship,2]+=np.interp((f+times[ship])*8,np.arange(len(height)),height)
        xy,inside=camera.project(f,times,coords)
        count=Counter()
        for i,(row,channel) in enumerate(zip(rows,ch)):
            state,part,face,port,t,alpha,*_=hits[i]
            source=4 if row<12480 else 6
            u,w=divmod(int(row//4)%3120,26)
            key=CHANNELS[channel]
            if flat[row]:
                kind='degenerate'
            elif not active[row]:
                kind='transparent'
            elif state<0:
                kind='unresolved'
            elif same[row] and not u and channel in (2,4):
                kind='original_lip'
            elif state==1:
                kind='zero_at_contact'
            elif not inside[i]:
                kind='offscreen'
            else:
                kind='in_frame'
            count[(key,kind,bool(inside[i]))]+=1
            if kind not in ('original_lip','transparent','degenerate'):
                records.append(dict(frame=f,port=source,u=u,w=w,tri=int(row%4),channel=key,
                    part=int(part),object=support[int(part)]['name'] if channel!=6 else 'arm',
                    face=int(face),time=float(t),coverage=alpha,point=coords[i].tolist(),
                    pixel=xy[i].tolist(),status=kind,original=bool(same[row])))
        totals.update(count)
        frames[f]=dict(transparent=int((~active).sum()),flat_nontransparent=int((flat&active).sum()),
                       drawable=int((active&~flat).sum()),hits=[[*k,v] for k,v in sorted(count.items())])
        if f%25==0:print(f,len(records),frames[f],flush=True)
    assert np.all(low>[-57,-50,-.5]) and np.all(high<[57,50,11])
    files=[HERE/name for name in ['facet.py','facet.cpp','flow.py','ribbon.py','clearance.cpp','clearance_bake.py']]
    files += [SOURCE/name for name in ['steel_native.py','drizzle.py','scud.py']]
    files += [V3/'spray.py',V3/'flight.py',MASTER/'keys.json',ROOT/'previewJet15R/release.npz',
              STEEL/'lift.bin',STEEL/'geometry.json']+[STEEL/f'tree{i}.bin' for i in range(4)]
    failures=[r for r in records if r['status'] not in ('offscreen','zero_at_contact')]
    report=dict(scope=[88,410],ports=PORTS,quads_per_frame=len(ids)//4,triangles_per_frame=len(ids),
        status='FAIL' if failures else 'PASS',
        methods=['両対角線について各2三角形。露光区間の始点終点の凸包で分離判定し、未分離時は時間を二分割、両方向の線分対三角形で交差と接触位置のcoverageを算出。',
                 '前後0.25コマ。機体は高さ表に沿って1/8コマに分割。支持腕は回転と摺動の上界、全姿勢の最低点で再検査。',
                 'originの第0列で位置と速度が原板と一致する口金と供給管は別計上。面積は3時刻、透明は全頂点のcoverageで判定。',
                 '画角は1280×720、接触時のカメラキーで分類。遮蔽・屈折・煙は未評価。'],
        hashes={p.name:sha(p) for p in files},frames_checked=len(frames),
        vertex_exposures=2*121*27*len(frames),quad_exposures=len(ids)//4*len(frames),
        triangle_totals={k:sum(r[k] for r in frames.values()) for k in ['drawable','transparent','flat_nontransparent']},
        contact_columns=['channel','classification','in_frame','triangles'],
        contacts=[[*key,v] for key,v in sorted(totals.items())],
        visible_conflicts=sum(r['status']=='in_frame' for r in records),
        unresolved=sum(r['status']=='unresolved' for r in records),
        bounds=[low.tolist(),high.tolist()],support_min_z=floor,arm_exclusions=excluded,
        positive_control=controls,
                total_triangles=len(ids)*len(frames),frames=frames,records=records)
    (OUT/'facet.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
    print(len(records),Counter((r['status'],r['object']) for r in records))


if __name__=='__main__':
    scan()
