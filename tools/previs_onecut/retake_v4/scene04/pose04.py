"""机の局所座標で評価する両腕と鉛筆。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pinch04 import *
from drafting import Rig,elbow,guide,ruler,stroke,rotate
import drafting
def preview(o,f,**args):
    for k,a in args.items():setattr(o,k,a)
def wrist_frame(rig,s):
    # 原点は手根、Yは中指の付け根、Xは示指から小指に通じる軸の逆方向
    y=rig.segment[s+'_Mid1'].normalized()
    dx=rig.segment[s+'_Index1']-rig.segment[s+'_Pinky1']
    z=dx.cross(y).normalized()
    return Matrix((y.cross(z),y,z)).transposed().to_quaternion()
class Poses(Rig):
    def __init__(self,sc):
        self.sc=sc
        super().__init__(sc)
        self.palm={s:wrist_frame(self,s)for s in 'LR'}
        self.side={}
        self.writer=read(HAND/'seated.json')
        self.poses=[(Quaternion(r['q']),np.array(r['a']),Vector(r['off'])/1000.)for r in self.writer['rows']]
        self.rule=sc.objects[RULER]
        self.rule.parent=sc.objects[GROUP]
        self.rule.scale=(1.34,)*3
        sc.objects[PENCIL].parent=self.marker
        self.pen=next(o for o in sc.objects[PENCIL].children_recursive if o.type=='MESH')
        self.edge=next(o for o in self.rule.children_recursive if o.type=='MESH')
        self.realkey=drafting.key
        drafting.key=preview
    def point(self,f):
        self.sc.frame_set(int(f),subframe=f%1.)
        self.frame(f);bpy.context.view_layer.update()
    def frame(self,n):
        drafting.key(self.rule,n,location=ruler(n)[0],rotation_quaternion=ruler(n)[1])
        super().frame(n)
    def digits(self,s,a):
        for digit,row in zip(DIGITS,a):
            for i,angles0 in enumerate(row,1):
                key=s+'_'+digit+str(i)
                self.basis[key]=rot(*angles0)if isinstance(angles0,(list,tuple,np.ndarray))else rot(angles0,0,0)
                self.size[key]=self.draw.scale[key]
    def solve(self,s,goal,spin,pole,b,g):
        u,l,h=[s+'_'+k for k in ('Upperarm','Forearm','Hand')]
        start=self.pos[self.parents[u]]+self.world[self.parents[u]]@self.segment[u]
        length=self.segment[l].length,self.segment[h].length
        d=(spin@self.palm[s])@Y
        before=elbow(start,goal,pole,*length)
        best=elbow(start,goal,goal-d*length[1],*length)
        super().solve(s,goal,spin,pole,b,g)
        self.side[s]=dict(shoulder=start,elbow=self.pos[l],wrist=goal,q=self.world[h],pole=pole,best=best,before=before,dir=d,
                      bend=degrees((goal-self.pos[l]).angle(d)),opt=degrees((goal-best).angle(d)))
    def log(self,n):
        print('t',n)
        for s,row in self.side.items():
            print(s,'anatomy',angle(self.palm[s]),'old',round(row['bend'],2),'possible',round(row['opt'],2))
            for k in ('shoulder','elbow','wrist','best','dir','q'):print(k,v(row[k]),end=' ')
            print()
class Areas(Skin):
    def __init__(self,sc):
        super().__init__(sc)
        m=self.o.evaluated_get(self.dg).data
        names=[g.name for g in self.o.vertex_groups]
        self.labels=np.array([names[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in m.vertices])
        self.tri=faces(m)
        for s in 'LR':
            for d in DIGITS:
                for j in ('','1','2','3'):
                    k=s+'_'+d+j
                    self.regions[k]=Region(self.tri,np.char.startswith(self.labels,k))
    def self_hit(self,v,s):
        area=self.regions[s+'_hand']
        b=area.tree(v)
        counts=Counter()
        for i,j in b.overlap(b):
            if i>=j or not set(area.faces[i]).isdisjoint(area.faces[j]):continue
            counts[tuple(sorted((str(self.labels[area.vertices[area.faces[k][0]]])for k in (i,j))))]+=1
        return counts
    def info(self,rig):
        p=self.vertices()
        head=self.regions['head'].tree(p)
        for s in ('L','R'):
            base=self.regions[s+'_hand']
            arm=self.regions[s+'_arm']
            print(s,'table',above(p[base.vertices]),'elbow',above(p[arm.vertices]),'hits',self.self_hit(p,s))
            if s=='R':continue
            hand=base.tree(p)
            hits=hand.overlap(head)
            print('chin overlap',len(hits))
            for d in DIGITS:
                pts=p[self.regions['L_'+d].vertices]
                x=min(((point,head.find_nearest(point))for point in pts),key=lambda z:z[1][3])
                print(d,'nearest',v(x[0]),v(x[1][0]),v(x[1][1]),round(1000*x[1][-1],3),'high',v(pts[pts[:,2].argmax()]))
