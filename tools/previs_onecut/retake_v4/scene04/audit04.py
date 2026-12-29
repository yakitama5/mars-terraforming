"""回転制約の実効性と部位別接触を本光と同じ細分と世界座標で検査する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch04 import *
from time import monotonic
from types import SimpleNamespace
from hashlib import sha256
ZROOM=rot(0,0,63)
ROOM=Vector((94.09386533184,22.93312232561,-15.22000038147))
BOTH=('L','R')
PENCIL_NAME='Pencil socket'
def smooth_q(q):
    n=q.normalized()
    return 2*math.atan2(math.hypot(n.x,n.y,n.z),abs(n.w))
def rig_view(sc):
    m=lambda name:next(o for o in sc.objects[name].children_recursive if o.type=='MESH')
    return SimpleNamespace(arm=sc.objects[RIG],pen=m(PENCIL),edge=m(RULER),marker=sc.objects[PENCIL_NAME])
def vec(a):return list(map(float,a))
def tolocal(p):return ZROOM.inverted()@(Vector(p)-ROOM)
def toworld(p):return ROOM+ZROOM@Vector(p)
def sheet_gap(p):
    return np.where((p[:,0]>.00715)&(p[:,0]<.47286)&(p[:,1]>.7025)&(p[:,1]<1.0575),p[:,2]-.7812,1).min()

class Inspect(Contacts):
    def __init__(self,sc):
        r=rig_view(sc)
        self.root=root=sc.objects[GROUP]
        assert root.parent is None and root.location.length<1e-6
        root.rotation_mode='QUATERNION'
        root.rotation_quaternion=ZROOM;root.location=ROOM
        sc.frame_set(115)
        bpy.context.view_layer.update()
        super().__init__(sc,r)
        self.record=read(Path(bpy.data.filepath).with_suffix('.json'))
        self.limits=self.record['limits']
        self.palm={s:Quaternion(q)for s,q in self.record['palm'].items()}
        self.rotation=numeric(ZROOM.to_matrix()).T
        self.origin=numeric(ROOM)
        self.last=None
        self.tool_names=['RIndex','RThumb','RMid']
        self.arm_capture=[s+'_'+name for s in BOTH for name in ('Clavicle','Upperarm','Forearm','Hand')]
        self.present=('[%s]'%bpy.app.version_string)
        self.extra=(.00715,.47286,.7025,1.0575,.7812)
        self.motion=[]
        self.path=None
    def relocal(self,ob):
        # 32bitの世界行列で実座標を計算してから倍精度で元の机に戻す
        q=coords(ob.data,ob.matrix_world)
        return np.ascontiguousarray((q-self.origin)@self.rotation.T)
    def update(self):
        o=self.o.evaluated_get(self.dg)
        assert len(o.data.vertices)==self.count
        self.xyz=self.relocal(o)
        self.t=triangulation(o.data)
        self.tools_xyz={}
        for k in self.which:
            if k in self.tools:
                ob=self.tools[k].evaluated_get(self.dg)
                pts=self.relocal(ob)
                self.zone[k].refresh(pts,self.parts[k])
                self.tools_xyz[k]=pts
            else:self.zone[k].refresh(self.xyz,self.t)
    def angles(self):
        # 全ての実行時制約を姿勢評価後に再読出し。制御骨の可動域と変形手首も別々に確認。
        arm=self.r.arm.evaluated_get(self.dg)
        self.arm=arm
        b=arm.pose.bones
        issues={}
        act=Strict.actual(self)
        errors={}
        for k,x in act.items():
            c=next(c for c in b[k].constraints if c.type=='LIMIT_ROTATION')
            assert c.is_valid and not c.mute and c.influence==1 and c.owner_space=='LOCAL'and c.euler_order=='XYZ'
            cmd=b[k].rotation_quaternion.normalized()
            delta=degrees(smooth_q(cmd.inverted()@rot(*x)))
            errors[k]=delta
            if delta>.004:issues['clip/'+k]=delta
            a,z=self.limits[k]
            if np.any(x<np.array(a)-.001)or np.any(x>np.array(z)+.001):issues['limit/'+k]=vec(x)
        poses={};arms={}
        for s in BOTH:
            wrist,driver=names(s)
            h=b[s+'_Hand'];fore=h.parent;up=fore.parent
            diff=degrees(smooth_q(b[driver].matrix.to_quaternion().inverted()@h.matrix.to_quaternion()))
            if diff>.001:issues['carpal/'+s]=diff
            D=b[s+'_Mid1'].head-h.head
            v0=h.head-fore.head
            bend=degrees(v0.angle(D))
            if bend>30:issues['bend/'+s]=bend
            poses[s]=dict(bend=bend,delta=diff,angles=vec(act[wrist]),
                  palm=vec((h.matrix.to_quaternion()@self.palm[s]).normalized()),forearm=vec(v0.normalized()))
        for k in self.arm_capture+['Head']:
            m=arm.matrix_world@b[k].matrix
            arms[k]=[vec(tolocal(m.translation)),vec(ZROOM.inverted()@m.to_quaternion())]
        return {k:vec(x)for k,x in act.items()},poses,arms,issues,max(errors.values())
    def inspect(self,f,images=False):
        self.sc.frame_set(math.floor(f),subframe=f%1.)
        self.update()
        row=self.scan(f)
        issue=row['issues']
        for a in ('LArm','RArm','LElbow','RElbow','pencil','ruler'):
            dt,pt=self.zone[a].floor(self.extra)
            if dt<0:issue['drawing/'+a]=float(dt*1000)
            if dt<1.:row['floor']['drawing/'+a]=[float(dt*1000),*pt[1:].tolist()]
        angles,wrist,arms,errs,peak=self.angles()
        issue.update(errs)
        marker=self.r.marker.evaluated_get(self.dg).matrix_world
        tip=tolocal(marker.translation)
        q=ZROOM.inverted()@marker.to_quaternion()
        shift=Vector((.205,.397,.7826))-tip
        r=Vector((1,-.286,0)).normalized()
        row.update(angles=angles,wrist=wrist,arms=arms,error=peak,tip=vec(tip),q=vec(q),other=vec(tip+q@Z*.185),
               length=1000.*r.dot(shift),lateral=1000.*abs(shift.dot(Vector((-r.y,r.x,0)))),
               ruler=[vec(tolocal(self.sc.objects[RULER].matrix_world.translation)),vec(ZROOM.inverted()@self.sc.objects[RULER].matrix_world.to_quaternion())])
        def require(label,x,a,z):
            if x<a or x>z:issue[label]=x
        if f<=130:
            require('chin',row['d']['LIndex/face'],.05,.60)
            require('elbow',row['floor']['paper/LElbow'][0],.1,.8)
        if f<=137:
            require('right',row['floor']['paper/RHand'][0],.05,.6)
        if 191<=f<=381:require('press',row['d']['LLimb/ruler'],.05,.65)
        if 269<=f<=307.5:
            require('touch',row['floor']['paper/pencil'][0],0,.20)
            require('line',row['lateral'],0,.3)
        if f>=175:
            row['grip']={}
            for k,t0 in [('RIndex',176),('RThumb',179),('RMid',198)]:
                pair=k+'/pencil'
                if pair not in row['surfaces']:continue
                a=row['surfaces'][pair]
                row['grip'][k]=vec(q.inverted()@(Vector(a[6:9])-tip)*1000.)
                if f>=t0:require(k,row['d'][pair],.03,.5)
        if self.last is not None:
            dt=f-self.last[0]
            row['sweep_s']=dt/30
            row['sweep_mm']={}
            for k in ('LHand','RHand','LElbow','RElbow','face','LArm','RArm'):
                ids=self.verts[k]
                d=self.xyz[ids]-self.last[1][ids]
                row['sweep_mm'][k]=float(1000.*np.sqrt(np.max(np.einsum('ij,ij->i',d,d))))
            for k in ('pencil','ruler'):
                d=self.tools_xyz[k]-self.last[2][k]
                row['sweep_mm'][k]=float(1000.*np.sqrt(np.max(np.einsum('ij,ij->i',d,d))))
        self.last=(f,self.xyz,self.tools_xyz)
        if images:export(self,row)
        return row
def export(self,row):
    # 検査用の比較画と別角度に使う実評価メッシュ。顔の範囲を含める。
    f=row['f']
    name=HAND/'mesh'/('%07d.npz'%round(f*32))
    name.parent.mkdir(exist_ok=True)
    data=dict(xyz=self.xyz.astype('f'),tri=self.t,pen=self.tools_xyz['pencil'].astype('f'),rule=self.tools_xyz['ruler'].astype('f'))
    np.savez(name,**data)
def run(mode):
    sc=bpy.context.scene
    s=Inspect(sc)
    start=monotonic()
    if mode=='sample':
        times=sorted(set([0,15,74,115,121,*range(130,220,2),*range(245,315,4),*range(338,405,3),420,446,494]))
    else:
        times=set(i/8 for i in range(3953))
        for a,b in [(130,205),(265,271),(306,314),(374,387)]:
            times.update(k/32 for k in range(a*32,b*32+1))
        times=sorted(times)
    logs=HAND/(mode+'.jsonl')
    plot={0,34,55,87,100,111,115,121,127,*range(130,221),*range(221,440,3),269,270,289,307,307.5,308,311,312.5,313,316,345,381,411,438}
    info=dict(times=times,units='mm for d and floor, metres for positions, degrees for angles',limits=s.limits,
        islands=s.islands,core=sha(HAND/'surfaces.dylib'),script=sha(Path(__file__)),mesh_source=sha(Path(bpy.data.filepath)),
        arcs=sha(HAND/(Path(bpy.data.filepath).stem+'.json')),counts={k:len(v)for k,v in s.ids.items()})
    dump(HAND/(mode+'_spec.json'),info)
    if mode!='sample':np.savez(HAND/'topology.npz',labels=s.labels,**s.parts)
    issues=Counter()
    with logs.open('w')as out:
        for i,f in enumerate(times):
            row=s.inspect(f,mode!='sample'and f in plot)
            if row['issues']:
                issues.update(list(row['issues']))
                if len(issues)<6 or i%60==0:print('ISSUE',f,row['issues'],flush=True)
            out.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n')
            if not i%100:
                out.flush()
                print('PROGRESS',i,len(times),f,round(monotonic()-start,1),issues,flush=True)
    print('END',len(times),round(monotonic()-start,2),issues,flush=True)
if __name__=='__main__':run(sys.argv[-1])
