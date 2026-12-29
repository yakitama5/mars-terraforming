from fitting import *
def setup(f):
    row=next(r for r in json.loads((ROOT/'motion07/report.json').read_text()) if r['f']==f)
    case=Jaw(121)
    case.angles=np.array([row['angles'][n]for n in case.digits if not n.endswith('4')]).reshape(5,3,3)
    case.wrist=np.array(row['angles']['L_PalmControl'])
    case.origin=np.array(row['arms']['L_Hand'][0])
    case.guide=rotation(row['arms']['L_Hand'][1])@case.frame.T@euler(case.wrist).T
    data=np.load(ROOT/f'motion07/{int(f*32):07}.npz')
    case.points=data['xyz'].astype('d')
    case.face.update(case.points)
    tags=np.load(OLD/'topology.npz')['labels']
    keys=tags[case.idx]
    return case,keys
if __name__=='__main__':
 for f in [307,120]:
    c,k=setup(f)
    for finger in ['Ring','Pinky','Index','Mid','Thumb']:
        a=c.place(c.wrist,c.angles)
        print(f,finger)
        for i in ['1','2','3','4']:
            ids=k=='L_'+finger+i
            if not ids.any(): continue
            print(i,np.round(1000*a[ids].mean(0),1),np.round(1000*a[ids,2].min()-782.5,1),np.round(np.linalg.norm(a[ids]-c.points[c.idx][ids],axis=1).max()*1e3,2))
        if f>200:
            for dx in [[-4,-6,-2],[-6,-9,-4],[-7,-10,-4],[-7,-13,-5],[-9,-15,-6],[-11,-17,-6]]:
                b=c.angles.copy()
                b[c.digits.index('L_'+finger+'1')//4,:,0]+=dx
                print(dx,round(1000*c.place(c.wrist,b)[np.char.startswith(k,'L_'+finger),2].min()-782.5,2))
def contact(f):
    c,k=setup(f)
    t=np.load(ROOT/'motion07'/f'{int(f*32):07}.npz')['tri']
    label=np.load(OLD/'topology.npz')['labels']
    pads=[Patches(t,(label==a)[t].any(1))for a in ('L_Index2','L_Index3','L_Thumb3','L_Mid3')]
    def dist(x,y):
        d=np.zeros(15)
        n=lib.pair_distance(x.buf,y.buf,0,.09,d.ctypes.data)
        return np.array([d[0]*1000 if not n else -n,*(d[3:6]*1000),*(d[6:9]*1000)])
    def pose(dx=np.zeros(12),detail=False):
        w=c.wrist+dx[:3]
        b=c.angles.copy()
        b[0,:,0]+=dx[3:6]
        b[0,0,2]+=dx[6]
        b[4,:,0]+=dx[7:10]
        b[4,0,2]+=dx[10]
        b[4,0,1]+=dx[11]
        c.points[c.idx]=c.place(w,b)
        for ob in pads:ob.update(c.points)
        r=np.array([dist(ob,c.face)for ob in pads]+[dist(pads[1],pads[2])])
        if detail:print(r.round(2))
        return r[:,0]
    return pose
