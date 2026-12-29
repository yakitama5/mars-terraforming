"""飛行士の周りを周回するカメラ候補の地球・着陸船・両手・旗との位置関係を投影する。"""
from search import *
DISTANT=ground.OUT/'space03'


def both():
    models=scene()
    frames=np.load(DISTANT/'actors.npz')
    for k in frames.files:models[k]=np.vstack([models[k],frames[k]])
    return models


def check(table,name,items):
    print('f   az  r  lmx lmy  bp eX eY air pole head top feet gap hand flag  lens')
    stack=[]
    for t,*key in table:
        a=opt(t,[t,*key])
        d=mono(items,t,a,5)
        print('%3d %4d %3.1f'%(t,turn(a),d['radius']),' '.join('%d'%round(t)for t in stats(d)[2:]),'%3.1f'%a[5],flush=True)
        if not name:continue
        prev=orbit.TRACK
        orbit.TRACK=lambda t:np.array(key)
        img,mask=view(items,t,4)
        orbit.TRACK=prev
        stack.append((f"F{t}   {turn(a):.1f}°   {a[5]:.1f} mm   地球 {mask['earth_read']:.0%}",img))
    if name:grid(BLOCKS/f'{name}.png','位置の検討   '+name,stack,3,455)


def review(track):
    orbit.TRACK=track
    analysis=orbit.measure()
    q=np.array(analysis['series'])
    a=q[(q[:,0]>=121)&(q[:,0]<=344)]
    print('arc, angle169to292, slowest',analysis['orbit_extent_deg'],analysis['sweep_deg'],a[a[:,5].argmin()].round(3))
    cam=np.array([orbit.track(t)for t in a[:,0]])
    earth=np.array([camera06.project(y[:3],y[3:5],y[5],np.array([24.,300.,48.5]))for y in cam])
    for name,y in [('position',cam[:,:3]),('angles',np.degrees(cam[:,3:5])),('lens',cam[:,5:6]),('az',a[:,4:5]),('earth',earth)]:
        for k in range(2):
            y=np.gradient(y,1/8,axis=0)
            speeds=np.linalg.norm(y,axis=1)
            print(name,'vs' if k==0 else 'a','peak/frame',round(speeds.max(),4),'F',a[speeds.argmax(),0])
