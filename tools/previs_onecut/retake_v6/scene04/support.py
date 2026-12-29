"""軸を肩と鉛筆芯に通し、紙、定規、机の三者に対する前腕の回旋余裕を推定。"""
from fitting import *
from rehearsal import pivot
from sections import regions

def sweep():
    topo=np.load(OLD/'topology.npz')
    labels=topo['labels']
    frames=(215,220,225,230,235,240,245,250,254,260,265,*range(269,314))
    skin=None
    for line in (OLD/'complete.jsonl').open():
        row=json.loads(line)
        f=int(row['f'])
        if f!=row['f'] or f not in frames:continue
        path=OLD/f'mesh/{f*32:07}.npz'
        if not path.exists():continue
        s,e,w=np.array([row['arms']['R_'+k][0]for k in ['Upperarm','Forearm','Hand']])
        tip=np.array(row['tip'])
        axis=tip-s
        axis/=np.linalg.norm(axis)
        data=np.load(path)
        if skin is None:skin,cloth=regions(labels,data['tri'])
        tri=data['tri']
        p=data['xyz'].astype(float)
        rule=data['rule'].astype(float)
        surface=Patches(topo['ruler'],np.arange(len(topo['ruler'])))
        surface.update(rule)
        arm=Patches(tri,skin[tri[:,0]])
        pen=Patches(topo['pencil'],np.arange(len(topo['pencil'])))
        def turn(points,t):
            v=points-tip
            a=np.deg2rad(t)
            return np.ascontiguousarray(tip+v*np.cos(a)+np.cross(axis,v)*np.sin(a)+(axis@v.T)[:,None]*axis*(1-np.cos(a)))
        def check(t):
            q=p.copy()
            q[skin]=turn(p[skin],t)
            arm.update(q)
            pen.update(turn(data['pen'],t))
            arm_z=(q[:,2]-np.where(q[:,0]<.41725,.7825,.78))*1000
            close=(skin&(q[:,0]<.52))
            return np.array([arm_z[close].min(),arm.gap(surface),pen.gap(surface)])
        from bandcheck import reconstruction
        patch,_=reconstruction(data,np.load(ROOT/'turnback.npz'))
        base=pivot(f)
        t=base
        while t<base+16:
            q=turn(patch,t)
            gap=(q[:,2]-np.where(q[:,0]<.41725,.7825,.78))*1000
            gap=gap[q[:,0]<.52].min()
            val=check(t)
            if gap<1.5 or (val<[3.,.4,.1]).any():break
            t+=1
        print(f,round(base,1),round(t,1),round(gap,2),round(val[0],2))
if __name__=='__main__':sweep()
