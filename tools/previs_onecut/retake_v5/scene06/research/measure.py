"""候補軌道の仮検査。元メッシュの三角面を使い、BVH実写の前に地球の再遮蔽を調べる。"""
from check import *
data=np.load(e.BLOCKS/'body.npz')
a=np.load(e.ground.DIR/'floor.npz')
axis=a['a'];h=a['z']
parts=['helmet','visor','suit','flag']
Y,X=np.meshgrid(*[np.linspace(-1,1,27)]*2)
ring=X*X+Y*Y<.998
X,Y=X[ring],Y[ring]

def unit(v):return v/np.linalg.norm(v)

def cast(t):
    a=o.track(t)
    cam=a[:3]
    w=unit(EARTH-cam)
    u=unit(np.cross(w,[0,0,1]))
    v=np.cross(u,w)
    disc=EARTH+7.000005*(X[:,None]*u+Y[:,None]*v)
    rays=disc-cam
    pixels=proj(a,disc)
    active=((pixels>=0)&(pixels<[1280,720])).all(1)
    blocked={}
    for name,key in [('suit','tri'),('flag','ft')]:
        # 頂点から光軸への距離で候補を縮め、前後両面の交差判定を行う。
        p=actor(name,t)-cam
        uv=p @ np.array([u,v,w]).T
        close=np.abs(uv[:,:2]).max(1)<=.028*uv[:,2]+.14
        tri=data[key]
        tri=tri[close[tri].any(1)]
        absd=uv[tri,2].max(1)
        r=.024*absd
        tri=tri[(((uv[tri,:2].min(1)<=r[:,None])&(uv[tri,:2].max(1)>=-r[:,None])).all(1))&(absd>0)]
        p0,p1,p2=p[tri].transpose(1,0,2)
        n=np.cross(p1-p0,p2-p0)
        z=(p0*n).sum(1)
        on=(rays@n.T)*z>0
        for q1,q2 in [(p0,p1),(p1,p2),(p2,p0)]:
            on&=(rays@np.cross(q1,q2).T)*z>=0
        hit=on.any(1)
        blocked[name]=int((active&hit).sum())
        active&=~hit
    # 絵の上での地球下端と稜線の隙間を、地形の非等間隔格子から試算する。
    y=axis[(axis>cam[1]+1.)&(axis<294.)][None,:]
    d=y-cam[1]
    slopes=(rays[:,0]/rays[:,1])[:,None]
    x=cam[0]+d*slopes
    i=np.searchsorted(axis,x)
    j=np.searchsorted(axis,y)
    k=(x-axis[i-1])/(axis[i]-axis[i-1])
    zz=h[j,i-1]*(1-k)+h[j,i]*k
    z=(zz-cam[2])/d
    slope_gap=(rays[:,2]/rays[:,1]-z.max(1))
    return dict(t=t,rays=len(rays),visible=int(active.sum()),blocked=blocked,
                terrain_px=float(slope_gap.min()*(1280/36)*a[5]))

if __name__=='__main__':
    t=np.arange(-130,3011)/8
    for name,curve in tracks.items():
        assert all(np.array_equal(curve(i),base(i))for i in t if i<=101 or i>=236)
    assert all(np.array_equal(tracks['ledge'](i),tracks['overhead'](i)) for i in t if i<=111 or i>=210)
    assert all(np.array_equal(tracks['passing'](i),tracks['overhead'](i)) for i in t if i<=155 or i>=210)
    o.TRACK=tracks['ledge']
    rays=[cast(float(t))for t in np.arange(103,230.25,.5)]
    (out/'ledge_rays.json').write_text(json.dumps(rays,indent=2))
    for q in rays:
        if q['t']<=117 or q['visible']<517:print(q)
    print('terrain',min(rays[26:],key=lambda r:r['terrain_px']))
    s=o.measure()
    rows=[test(float(t)) for t in np.arange(116,230.25,.5)]
    d=dict(camera={k:s[k]for k in ['orbit_extent_deg','minimum_speed_m_s','sweep_deg']},rows=rows)
    (out/'ledge_metrics.json').write_text(json.dumps(d,indent=2))
    print(d['camera'])
    for lo,hi in [(116,230),(123,190),(130,190),(143,175),(190,218)]:
        g=[r for r in rows if lo<=r['t']<=hi]
        print(lo,hi)
        for key in ['lm_l','lm_s','lm_left','lm_right','anten','feet','flag_top','postedge','helmet_globe','es','ef','top']:
            row=min(g,key=lambda r:r[key])
            print(key,round(row[key],3),row['t'])
