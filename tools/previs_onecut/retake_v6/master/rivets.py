"""既存外板の締結具の中心を実カメラから三角面へ逆投影する。船体ローカルで保存する。"""
from glass import *
MARKS=np.array([(566,169),(655,171),(753,173),(818,240),(818,351),(819,468),
                (745,530),(650,514),(549,497),(481,420),(487,320),(494,232),
                (849,249),(916,211),(1016,261),(1088,295),(1161,332),(1217,390),
                (1229,449),(1176,493),(1057,515),(928,536),(852,466),(851,355)],float)

def survey(folder):
    origin=OUT/'scene07'
    root=origin/folder
    source=origin/'exchange03/frames/0179.png'
    r=signed(source)['state']['view']
    X=view(r)
    cam=(np.linalg.inv(np.array(r['actual']['AURORA_ROOT']['matrix']))@np.array(r['camera']['camera_world']))[:3,3]
    model=root/'tripo_node_01a28cea.npz'
    v=np.load(model)
    p,t=v['xyz'],v['tri']
    uv=X(dict(points=p,local=np.eye(4)))
    projected=uv[t]
    left=projected.min(1)
    right=projected.max(1)
    out=[]
    preview=get(source)
    for u in MARKS:
        a=np.where(((left<=u)&(right>=u)).all(1))[0]
        hits=[]
        for j in a:
            lam=np.linalg.solve(np.c_[projected[j],np.ones(3)].T,np.r_[u,1.])
            if min(lam)<-.00005:continue
            # 透視投影の深度を戻してから重心座標を実空間に使う。
            pts=p[t[j]]
            A=np.linalg.inv(r['camera']['camera_world'])@np.asarray(r['actual']['AURORA_ROOT']['matrix'])
            depth=pts@A[2,:3]+A[2,3]
            bary=lam/depth
            local=(bary/bary.sum())@pts
            hits.append((np.linalg.norm(local-cam),int(j),local))
        distance,idx,point=sorted(hits,key=lambda q:q[0])[0]
        check=X(dict(points=point[None],local=np.eye(4)))[0]
        assert np.linalg.norm(check-u)<.001
        radius=10.8*distance*36/(1280*r['camera']['lens_mm'])
        out.append(dict(face=idx,point=point.tolist(),r=float(radius),mark=u.tolist()))
        cv2.circle(preview,u.astype(int),13,(50,210,250),1,cv2.LINE_AA)
    assert cv2.imwrite(str(root/'reserved.png'),preview)
    dump(root/'centers.json',dict(rows=out,pose=sha(source.with_suffix('.json')),mesh=sha(model)))
    for row in out:
        print('    ('+', '.join(f'{v:.6f}'for v in [*row['point'],row['r']])+'),')

if __name__=='__main__':survey(sys.argv[1])
