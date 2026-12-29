"""撮影前の動作検査と、撮影直前の実変形・時刻・陰影・反射の対応。"""
from grade06 import *
from topography06 import Floor,sun
from shots06 import DECK,PRIMARY
from analysis06 import timeline
def project(p,cam):
    local=(p-np.array(cam['position_m'])/S)@np.array(cam['camera_world'])[:3,:3]
    return np.array([640.,360.])+np.array([1280.,-720.])*.5*local[...,:2]/-local[...,2:3]*np.asarray(cam['projection']).diagonal()[:2]
def intercept(p,floor):
    travel=np.arange(0,7.5,.0005)
    march=p+travel[:,None]*sun()
    it=np.flatnonzero(march[:,2]<=floor.sample(*march[:,:2].T))[0]
    a,b=travel[it-1],travel[it]
    for _ in range(36):
        u=.5*(a+b)
        q=p+u*sun()
        if q[2]<=floor.sample(*q[:2]):b=u
        else:a=u
    return p+b*sun()
def split(folder,qa,rows,group):
    floor=Floor()
    data={}
    for t in [45,82,93]:
        cam=read(folder/group/f'{t:04}.json')['camera']
        arm={}
        for s in ['Left','Right']:
            before=y(image(folder,t,group))
            delta=y(image(folder,t,s.lower()))-before
            y0,x0=np.mgrid[:720,:1280]
            roi=(x0>500)&(x0<1150)&(y0<270)
            live=roi&(delta>45.)
            v,u=np.where(live)
            line={}
            for joint in ['Hand','ForeArm','Arm','Thumb','Index','Ring']:
                if joint in ('Hand','ForeArm','Arm'):p=np.array(rows[t]['joints'][s+joint])
                else:p=np.array(rows[t]['shaft'])+rows[t][s]['support'][joint]['point']
                q=intercept(p,floor)
                x,z=project(q,cam)
                rr=((x-x0)**2+(z-y0)**2)<18**2
                line[joint]=dict(origin=p.tolist(),surface=q.tolist(),pixel=[x,z],bright=int(live[rr].sum()),peak=float(delta[rr].max(initial=0.)))
            arm[s]=dict(count=len(v),line=line,box=[int(u.min()),int(v.min()),int(u.max()),int(v.max())]if len(v)else None)
        data[t]=arm
        print('STEP shadows',t,[(k,r['count'],np.round(r['line']['Hand']['pixel']).astype(int).tolist(),r['line']['Hand']['bright'])for k,r in arm.items()])
    dump(qa/'shadows.json',data)
def audit(folder,motion,group='main'):
    qa=folder/'qa'
    data,rows,cam=timeline(motion)
    matches=[]
    for t in PRIMARY:
        path=folder/group/f'{t:04}.json'
        s=read(path)
        body=s['body']['geometry']['tripo_node_01a28cb2']['geometry']
        mismatch={k for k,v in s['camera'].items()if cam[t][k]!=v}
        assert cam[t]['relative_frame']==t-360 and s['camera']['relative_frame']==t
        mismatch.discard('relative_frame')
        matches.append(dict(t=t,body=body,same=body==rows[t]['geometry'],different_fields=sorted(mismatch),shot=sha(path),action=rows[t]['action']))
    print('STEP same',len(matches),sum(r['same']for r in matches),[r['t']for r in matches if not r['same']][:6],set(k for r in matches for k in r['different_fields']))
    dump(qa/'correspondence.json',matches)
    split(folder,qa,rows,group)
    x=read(qa/'transmission.json')
    o=read(qa/'oldT.json')
    frames=list(range(9,22))
    plot(qa/'sampling.png','透過のみ128標本にした窓の出入り　輝度と粒状差　同時刻の32標本対照',frames,[
      ('T HF',{k:[x[j]['hp'][i]['sigma']for j in frames]for i,k in enumerate(('original','delivered'))}),
      ('image HF',{k:[o[str(j)]['hp'][i]['sigma']for j in frames]for i,k in enumerate(('delivered','original'))}),
      ('Y MAE',dict(adjacent=[x[j]['natural']['luma']['mae']for j in frames],variant=[o[str(j)]['luma']['mae']for j in frames]))],[10,20])
    main=read(folder/group/'0029.json')
    moon=read(folder/'lunar/0029.json')
    assert main['body']==moon['body']and main['camera']==moon['camera']
    assert all(main['optics'][k]==moon['optics'][k]for k in ['F','T','film','gain'])
    with np.load(folder/group/'0029.npz')as a,np.load(folder/'lunar/0029.npz')as b:
        result={k:dist(a[k]-b[k])for k in ['F','combined']}
    dump(qa/'switch.json',dict(F=main['optics']['F'],T=main['optics']['T'],film=main['optics']['film'],maps_equal=True,independent=result,comparison=read(qa/'lunar.json')['29']))
    assert all(r['same']and not r['different_fields']for r in matches)
if __name__=='__main__':
    audit(HOME/sys.argv[1],HOME/sys.argv[2])
