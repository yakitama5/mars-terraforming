"""飛行士を中心にした球面で距離・傾き・方位を設計。月面の凸包の投影を毎フレーム比較。"""
import importlib
from explore import *
from framing import position,model as bodies
from panels import curves


def opt(t,key):
    prev=orbit.TRACK
    orbit.TRACK=lambda t:key[1:]
    a=orbit.track(t)
    orbit.TRACK=prev
    return a


def turn(a):
    return np.degrees(np.arctan2(a[0]-orbit.PIVOT[0],-a[1]+orbit.PIVOT[1]))


def mono(model,t,a,step=7):
    def compute(p):
        return camera06.project(a[:3],a[3:5],a[5],p)
    def points(key):
        return model[key][t-103]
    def box(p):
        return np.asarray((p[:,0].min(),p[:,1].min(),p[:,0].max(),p[:,1].max()))
    def outline(key):
        return box(compute(points(key)[::step]))
    geo=points('flag')
    bars=geo[(geo[:,2]>1.23)&(np.hypot(*geo[:,:2].T)<.034)]
    lm=box(compute(model['lm'][::step]))
    p=box(compute(bars))
    body=outline('suit')
    helmet=outline('helmet')
    visor=outline('visor')
    left,right=outline('left'),outline('right')
    x,y=compute(np.array([[24.,300.,48.5]]))[0]
    d=a[5]*1280/36*7/300.*1.035
    earth=np.array([x-d,y-d,x+d,y+d])
    return dict(t=t,az=turn(a),radius=np.linalg.norm(a[:2]-orbit.PIVOT),module=lm,flag=outline('flag'),post=p,helmet=helmet,
             body=body,visor=visor,left=left,right=right,earth=earth,earth_pos=(x,y),star_radius=d,
             pole_clear=p[0]-earth[2],air_gap=min(helmet[1],body[1])-earth[3],
             separated=p[0]-max(helmet[2],visor[2]),clearance=body[0]-lm[2],head_x=(helmet[0]+helmet[2])*.5,
             hand_visible_from_left=min(p[0]-left[0],p[0]-right[0]))


def stats(r):
    return [r['t'],r['az'],r['module'][0],r['module'][1],r['clearance'],*r['earth_pos'],r['air_gap'],
                r['pole_clear'],r['head_x'],r['helmet'][1],r['body'][3],r['separated'],r['hand_visible_from_left'],r['flag'][2]]


def sample(table,name,model):
    print('f az lmx lmy bp eX eY air pole head top feet gap hand flag')
    stack=[]
    for t,*key in table:
        a=opt(t,[t,*key])
        detail=mono(model,t,a)
        print(' '.join('%d'%round(t)for t in stats(detail)),flush=True)
        prev=orbit.TRACK
        orbit.TRACK=lambda t:np.array(key)
        im,d=view(model,t,4)
        orbit.TRACK=prev
        stack.append((f"F{t}   方位{turn(a):.1f}°    左{d['left_read']:.0%} 右{d['right_read']:.0%}",im))
    grid(BLOCKS/f'{name}.png','位置の検討   '+name,stack,3,455)


if __name__=='__main__':
    m=scene()
    sample([(143,A,R,Z,.05,-.20,L) for A in [-18,-10,-5,0]for R,L,Z in [(.92,-3,.24),(.79,-7,.11),(.68,-10,.06)]],'search',m)
