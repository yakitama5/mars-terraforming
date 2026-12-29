"""手首を曲げて届かせず、鉛筆と前腕を一体として筆記に向ける。"""
from pickup04 import *
def extract_start(rig,s):
    k=s+'_Upperarm';p=rig.parents[k]
    return rig.pos[p]+rig.world[p]@rig.segment[k]
def evaluate(rig,s,wrist,q,pole,ratio):
    start=extract_start(rig,s)
    joint,best=solution(rig,s,start,wrist,q,pole,ratio)
    palm=q@rig.palm[s]
    axis=(wrist-joint).normalized()
    guide,a=pose_axes(palm,axis)
    return a,joint,guide
class Curves(Pick):
    def right(self,n,t,out,away):
        super().right(n,t,out,away)
        if n<=182:return
        pos=self.marker.location.copy()
        spin=self.marker.rotation_quaternion.copy()
        ref=self.side['R']
        p0=ref['wrist']
        q0=ref['q']
        pole=ref['pole']
        # 在紙中の芯は不動、筆記後は掌と芯を一体のまま傾ける。
        def query(v0):
            d=rot(*v0)
            h=pos+d@(p0-pos);q=d@q0
            a,el,guide=evaluate(self,'R',h,q,pole,self.ratio)
            return np.array([a[0],a[2]]),h,q,d
        ang=np.zeros(3)
        for _ in range(4):
            v0,*_=query(ang)
            z=np.array([16.,11.5])
            target=z*np.tanh(v0/z)
            J=np.array([(query(ang+dx)[0]-v0)/.08 for dx in np.eye(3)*.08]).T
            delta=np.linalg.solve(J.T@J+np.eye(3)*.18,J.T@(target-v0)-.18*ang)
            ang+=np.clip(delta,-10,10)
        w=curve(n,182,13)
        self.shift=ang*w
        a,h,q,d=query(self.shift)
        self.solve('R',h,q,pole,1.,t)
        drafting.key(self.marker,n,location=pos,rotation_quaternion=d@spin)
    def solve(self,s,goal,spin,pole,b,g):
        if s=="R" and self.n<166:
            U=extract_start(self,s)
            E,_=solution(self,s,U,goal,spin,pole,self.ratio)
            pole=E+Z*(.044*(1.-curve(self.n,136,30)))
            self.ratio=0
        if s=='L':
            n=self.n
            grant=curve(n,135,10)*(1.-curve(n,171,16))+curve(n,384,15)
            if grant>0:
                a,el,guide=evaluate(self,s,goal,spin,pole,self.ratio)
                a0=np.array([14.,8.,9.])
                limited=a0*np.tanh(a/a0)
                spin=turn(spin,guide@rot(*limited)@self.palm[s].inverted(),grant)
        super().solve(s,goal,spin,pole,b,g)
