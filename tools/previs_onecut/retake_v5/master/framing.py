"""同じ撮影行列で手袋・竿・着陸船の全頂点を投影。凸包の分離軸で保守的に下限を出す。"""
from panels import *
from plates import *

RIG=MOON/'space02'
sys.path.insert(0,str(BASE/'retake_v4/scene06'))
import ast
assignment=next(s for s in ast.parse((BASE/'retake_v4/scene06/base06.py').read_text()).body
              if isinstance(s,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='S' for t in s.targets))
S=ast.literal_eval(assignment.value)


def hull(points,cam):
    loc=np.array(cam['position_m'])/S
    R=np.asarray(cam['camera_world'])[:3,:3]
    q=(points-loc)@R
    assert cam['sensor_fit']=='HORIZONTAL' and cam['shift']==[0.,0.] and q[:,2].max()<0
    uv=[640,360]+q[:,:2]/(-q[:,2:])*[1,-1]*(cam['lens_mm']*1280/cam['sensor_mm'])
    return cv2.convexHull(uv.astype('f'))[:,0].astype(float)


def distance(a,b):
    def axes(poly):
        xy=np.roll(poly,1,axis=0)-poly
        return (xy/np.linalg.norm(xy,axis=1)[:,None])[:,::-1]*[1,-1]
    directions=np.vstack([axes(a),axes(b)])
    u,v=a@directions.T,b@directions.T
    return float(np.maximum(u.min(0)-v.max(0),v.min(0)-u.max(0)).max())


def model():
    data=read(RIG/'scene.json')
    assert data['script']==sha(SRC/'scene06/blocks.py')
    assert data['actors']==sha(RIG/'actors.npz') and data['lander']==sha(RIG/'lm.npz')
    with np.load(RIG/'lm.npz')as lm:apparatus=np.vstack([lm[n] for n in lm.files])
    with np.load(RIG/'actors.npz')as a:hand={k:a[k]for k in ['left','right','flag']}
    return apparatus,hand,data


def position(geom,f,cam):
    lm,actors,data=geom
    lander=hull(lm,cam)
    pole=actors['flag'][f-data['start']]
    post=hull(pole[(pole[:,2]<1.70)&(np.hypot(*pole[:,:2].T)<.034)],cam)
    outlines={name:hull(actors[name][f-data['start']],cam)for name in ('left','right')}
    gaps={name:distance(lander,group)for name,group in {**outlines,'post':post}.items()}
    return dict(frame=f,**gaps),dict(lander=lander,**outlines,post=post)


def report(index):
    geom=model()
    out=book('A',index)/'06'
    series=[]
    tiles=[]
    for f in range(133,197):
        cam=read(out/f'plates/frames/{f:04}.json')['camera']
        result,hulls=position(geom,f,cam)
        series.append(result)
        if f in [139,143,149,153,159,164,167,169,171,174,178,182,185,190,196]:
            image=picture(out/f'film/{f:04}.png')
            for (name,contour),color in zip(hulls.items(),[(13,177,248),(246,230,100),(244,184,78),(109,241,134)]):
                cv2.polylines(image,[np.rint(contour).astype('i')],True,color,2,cv2.LINE_AA)
            tiles.append((f"F{f}  手袋と船体 ≥ {min(result['left'],result['right']):.1f}px",image))
    grid(out/'separation.png','06   着陸船の脚部と手元の視差',tiles,3,580,
        '橙が着陸船全体、水色が左右の手袋、緑が竿の外接凸包。重なりがなければ実輪郭の間隔は表示値以上。')
    checks={}
    for left,right in ((143,153),(153,178),(133,196)):
        group=[r for r in series if left<=r['frame']<=right]
        checks[f'{left}..{right}']={k:min(r[k]for r in group)for k in ['left','right','post']}
    assert min(checks['153..178'].values())>0
    save(out/'separation.json',dict(source=geom[2],lander_vertices=len(geom[0]),measurements=series,
                                  lower_bound_px=checks,model_scale=S))
    print('SEPARATED',checks)
    return checks


if __name__=='__main__':report(*sys.argv[1:])
