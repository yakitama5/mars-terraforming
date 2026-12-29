"""細分した三角形を変形後に再取得し、部位をまたぐ面も測定する。"""
import ctypes as ct
from limits04 import *
from collections import Counter
from itertools import combinations
D,I,P=ct.c_double,ct.c_int,ct.c_void_p
lib=ct.CDLL(str(HAND/'surfaces.dylib'))
for name,restype,types in [
    ('init',P,[I]),('release',None,[P]),('refit',None,[P,P,P]),
    ('pair_distance',I,[P,P,I,D,P]),('floor_gap',D,[P,P,P]),('inside',I,[P,P])]:
    f=getattr(lib,name);f.argtypes=types;f.restype=restype
def addr(a):return a.ctypes.data
def double_array(a):return np.ascontiguousarray(a,'d')
class Surface:
    def __init__(self,group,ids):
        self.group=group
        self.ids=ids
        assert len(ids)
        self.mesh=lib.init(len(ids))
    def refresh(self,p,tri):
        t=np.ascontiguousarray(tri[self.ids],'i')
        assert p.dtype==np.float64 and p.flags.c_contiguous
        lib.refit(self.mesh,addr(p),addr(t))
    def pair(self,b,maxgap=.001):
        out=np.zeros(15)
        hits=lib.pair_distance(self.mesh,b.mesh,int(self.group==b.group),maxgap,addr(out))
        return hits,out
    def floor(self,rect):
        out=np.zeros(4)
        h=double_array(rect)
        delta=lib.floor_gap(self.mesh,addr(h),addr(out))
        return delta,out
    def inside(self,x):
        point=double_array(x)
        return lib.inside(self.mesh,addr(point))
    def __del__(self):
        if 'lib' in globals():lib.release(self.mesh)
def triangulation(mesh):
    mesh.calc_loop_triangles()
    a=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',a.ravel())
    return a
def components(m):
    # 各メッシュ島の同定。元の腕と巻袖は独立の部品
    links=np.zeros((len(m.edges),2),'i')
    m.edges.foreach_get('vertices',links.ravel())
    parent=np.arange(len(m.vertices),dtype=int)
    def find(i):
        while i!=parent[i]:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,j in links:parent[find(i)]=find(j)
    ids=np.array([find(i)for i in parent])
    ct=Counter(ids)
    return [np.flatnonzero(ids==i)for i,n in ct.most_common()]
def matches(labels,test):return np.array([s.startswith(test)for s in labels])
def pattern(side,*tags):return tuple(side+'_'+d for d in tags)
class Contacts:
    def __init__(self,sc,rig):
        self.sc=sc;self.r=rig
        self.o=sc.objects[BODY]
        self.o.modifiers['S04_Subsurf'].levels=self.o.modifiers['S04_Subsurf'].render_levels
        self.sc.render.use_simplify=False
        self.dg=bpy.context.evaluated_depsgraph_get()
        o=self.o.evaluated_get(self.dg)
        m=o.data
        self.count=len(m.vertices)
        names=[g.name for g in self.o.vertex_groups]
        self.labels=labels=np.array([names[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in m.vertices])
        self.verts={};self.zone={};self.counts={}
        tri=triangulation(m)
        parts=components(m)
        self.islands=[]
        for piece in parts:
            kinds=Counter(labels[piece])
            self.islands.append((len(piece),[(str(k),n)for k,n in kinds.most_common(4)]))
        # 変形後に三角化の対角線が変わっても部位を欠かさないようポリゴン領域で選別
        polygon=np.empty(len(tri),'i')
        m.loop_triangles.foreach_get('polygon_index',polygon)
        poly=np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',poly)
        starts=np.empty(len(m.polygons),'i')
        m.polygons.foreach_get('loop_start',starts)
        def add(name,mask):
            self.verts[name]=np.flatnonzero(mask)
            ix=np.flatnonzero(np.maximum.reduceat(mask[poly],starts)[polygon])
            self.zone[name]=Surface('skin',ix)
        left=matches(labels,'L_');right=matches(labels,'R_')
        whole_mask=np.zeros(len(m.vertices),bool)
        both=np.zeros(len(m.vertices),bool)
        for s in 'LR':
            side=left if s=='L'else right
            lab=labels[parts[0][0]]
            island=next(piece for piece in parts if any(labels[piece]=='%s_Index2'%s))
            arm=np.zeros(len(m.vertices),bool)
            arm[island]=True
            whole_mask|=arm
            hand=matches(labels,pattern(s,*DIGITS,'Hand'))
            sleeve=matches(labels,pattern(s,'Upperarm','Forearm'))&~arm
            both|=sleeve
            add(s+'Hand',hand)
            add(s+'Arm',arm)
            add(s+'Elbow',sleeve)
            add(s+'Limb',arm|sleeve)
            add(s+'Wrist',arm&~hand)
            for digit in DIGITS:
                add(s+digit,matches(labels,s+'_'+digit))
        add('face',matches(labels,('Head','Neck')))
        add('chest',matches(labels,('Spine','Neck','Pelvis')))
        add('body',~whole_mask&~both)
        add('shirt',np.isin(np.arange(len(labels)),parts[1]))
        add('skin',np.ones(len(m.vertices),bool))
        self.tools={'pencil':rig.pen,'ruler':rig.edge}
        self.parts={}
        for k,obj in self.tools.items():
            ev=obj.evaluated_get(self.dg)
            tt=triangulation(ev.data)
            self.parts[k]=tt
            self.zone[k]=Surface(k,np.arange(len(tt)))
        self.ids={k:z.ids for k,z in self.zone.items()}
        self.which={k for k in self.zone if k not in ('skin','shirt')}
    def update(self):
        o=self.o.evaluated_get(self.dg)
        mesh=o.data
        assert len(mesh.vertices)==self.count
        self.xyz=double_array(coords(mesh,o.matrix_world))
        self.t=triangulation(mesh)
        self.tools_xyz={}
        for k in self.which:
            if k in self.tools:
                ob=self.tools[k].evaluated_get(self.dg)
                pts=double_array(coords(ob.data,ob.matrix_world))
                self.zone[k].refresh(pts,self.parts[k])
                self.tools_xyz[k]=pts
            else:self.zone[k].refresh(self.xyz,self.t)
    def scan(self,f,extras=False):
        z=self.zone
        issues={};dist={};overlaps={};surfaces={};hits={}
        def test(a,b,gap=0.,record=False,legacy=False):
            name=a+'/'+b
            n,res=z[a].pair(z[b],gap)
            if n:
                if not legacy:issues[name]=n
                else:overlaps[name]=n
                hits[name]=res[3:6].tolist()
            if gap>0:
                dist[name]=float(res[0]*1000)
                if record and res[1]>=0:surfaces[name]=res.tolist()
        for a in ('LHand','RHand'):
            test(a,a)
            test(a,a[0]+'Wrist')
            test(a,'chest',.001)
            test(a,'face',.004,a[0]=='L'and f<146)
            test(a,a[0]+'Elbow',.001)
        for s in 'LR':
            test(s+'Arm',s+'Arm',0.,False,True)
            test(s+'Arm','body',.001)
            test(s+'Elbow',s+'Elbow',0.,False,True)
            test(s+'Elbow',s+'Arm',0.,False,True)
            test(s+'Elbow','face',.001)
            test(s+'Elbow','chest',0.,False,True)
            test(s+'Limb','pencil',.002)
            test(s+'Limb','ruler',.002,True)
        test('LLimb','RLimb',.003)
        test('body','pencil',.001)
        test('body','ruler',.001)
        test('pencil','ruler',.002)
        if f<146:
            for d in ('Index','Mid','Thumb'):test('L'+d,'face',.005,True)
        if f>=148:
            for d in ('Index','Mid','Thumb'):test('R'+d,'pencil',.025,True)
        floors={}
        for a in ('LHand','RHand','LArm','RArm','LElbow','RElbow','pencil','ruler'):
            for prefix,rect in [('desk',TABLE),('paper',SHEET)]:
                dt,pt=z[a].floor(rect);name=prefix+'/'+a
                if dt<0:issues[name]=round(dt*1000,5)
                if dt<1.:
                    floors[name]=[float(dt*1000),*pt[1:].tolist()]
        # 連続な鉛筆と閉曲面の内包は、露光ごとの交差と別に3方向で判定
        nesting={}
        for k in self.tools:
            probes=self.tools_xyz[k]
            for item in ('LArm','RArm'):
                counts=[z[item].inside(p) for p in probes[::max(1,len(probes)//7)]]
                nesting[k+'/'+item]=max(counts)
                if max(counts)==3:issues['inside/'+k+'/'+item]=3
        return dict(f=f,d=dist,hits=hits,overlaps=overlaps,issues=issues,floor=floors,surfaces=surfaces,inside=nesting)
