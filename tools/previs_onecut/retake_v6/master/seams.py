"""章内の撮り直しの出入り口。6標本の外挿を旧軌道との直比較で補う。"""
from timeline import *
import numpy as np
from gates import book

# Claude Code (Opus 5.6) に両側の速度差を求める汎用関数を依頼。
def camera_seam(mats, focal, fps=30):
    """継ぎ目(t=0)の両側差を返す。サンプルからの検出用で、C1連続の数学的証明ではない。"""
    import numpy as np
    M, f = np.asarray(mats, dtype=float), np.asarray(focal, dtype=float)
    if M.shape != (6, 4, 4) or f.shape != (6,) or not (np.isfinite(M).all() and np.isfinite(f).all()):
        raise ValueError("有限値の4×4行列6枚と焦点距離6個が必要")
    if not (np.isfinite(fps) and fps > 0):
        raise ValueError("fpsは正の有限値")
    R, p, I = M[:, :3, :3], M[:, :3, 3], np.eye(3)
    if np.abs(R.transpose(0, 2, 1) @ R - I).max() > 1e-5 or (np.linalg.det(R) <= 0).any():
        raise ValueError("左3×3は回転行列(スケール・反転なし)が必要")

    def log(A):
        # 四元数の最大成分を軸に復元し、微小角でもπ付近でも桁落ちを避ける
        t, Q = np.trace(A), np.empty((4, 4))
        Q[0, 0] = 1 + t
        Q[0, 1:] = Q[1:, 0] = A[2, 1] - A[1, 2], A[0, 2] - A[2, 0], A[1, 0] - A[0, 1]
        Q[1:, 1:] = A + A.T + (1 - t) * I
        q = Q[np.argmax(np.diag(Q))]
        q = q / np.linalg.norm(q) * (-1 if q[0] < 0 else 1)
        n = np.linalg.norm(q[1:])
        return q[1:] * (2 * np.arctan2(n, q[0]) / n if n > 0 else 2.0)

    def exp_jac(r):
        # 回転行列と左ヤコビアン(回転ベクトルの微分を角速度へ変換)
        h = np.linalg.norm(r)
        K = np.array([[0, -r[2], r[1]], [r[2], 0, -r[0]], [-r[1], r[0], 0]])
        a, b = np.sinc(h / np.pi), 0.5 * np.sinc(h / (2 * np.pi)) ** 2
        c = 1 / 6 - h * h / 120 if h < 1e-2 else (1 - a) / (h * h)
        return I + a * K + b * K @ K, I + b * K + c * K @ K

    # 3点二次補間をt=0へ外挿する値の重みと微分の重み(行は左側、右側)
    W = np.array([[0.375, -1.25, 1.875], [1.875, -1.25, 0.375]])
    D = np.array([[1.0, -3.0, 2.0], [-2.0, 3.0, -1.0]]) * fps

    def fit(x):
        x = x.reshape(2, 3, -1)
        return np.einsum("si,sik->sk", W, x), np.einsum("si,sik->sk", D, x)

    # 共通基準は中央2姿勢の中間。各姿勢は基準からπ未満の回転を前提とする
    ref = R[2] @ exp_jac(log(R[2].T @ R[3]) / 2)[0]
    (pos, vel), (foc, fv) = fit(p - p[2]), fit(f)
    rot, rv = fit(np.array([log(ref.T @ A) for A in R]))
    (EL, JL), (ER, JR) = exp_jac(rot[0]), exp_jac(rot[1])
    gap = lambda x: float(np.linalg.norm(x[1] - x[0]))
    # 倍精度の丸め誤差以下の速度だけを停留とみなす
    s, tol = np.linalg.norm(vel, axis=1), 64 * np.finfo(float).eps * np.abs(p).max() * fps
    cos = None if s.min() <= tol else float(np.clip((vel[0] / s[0]) @ (vel[1] / s[1]), -1, 1))
    return {"position_m": gap(pos), "rotation_rad": float(np.linalg.norm(log(EL.T @ ER))),
            "focal_mm": gap(foc), "velocity_m_s": gap(vel),
            "angular_velocity_rad_s": gap((JL @ rv[0], JR @ rv[1])),
            "focal_velocity_mm_s": gap(fv), "tangent_cosine": cos}

def proof():
    t=(np.arange(6)-2.5)/30
    m=np.repeat(np.eye(4)[None],6,0)
    m[:,0,3]=t+t*t
    a=.1*t+.04*t*t
    m[:,0,0]=m[:,1,1]=np.cos(a)
    m[:,1,0]=np.sin(a)
    m[:,0,1]=-np.sin(a)
    lens=30.+.6*t+1.9*t*t
    report=camera_seam(m,lens)
    assert all(q<1.e-10 for k,q in report.items()if k!='tangent_cosine')
    assert report['tangent_cosine']>.999999
    m[3:,0,3]+=1.
    lens[3:]+=.05*t[3:]
    q=camera_seam(m,lens)
    assert np.isclose(q['focal_velocity_mm_s'],.05)and np.isclose(q['position_m'],1.)

def analyze(root):
    newer=read(root/'order.json') if root else None
    result={}
    for s,f in [(2,370),(2,705),(2,721),(4,16),(4,546),(5,16)]:
        def source(r):
            # 再利用区間は現像済みv5の原画。その撮影記録へはv5の納品台帳から戻る。
            if r.get('rendered') is False:
                original=prior()[OLD[s-1]+r['frame']-1]
                assert r['input_hash']==original['source']==sha(BASE/r['input'])
                assert original['frame']==r['frame'] and original['scene']==s
                r=original
            path=(BASE/r['input']).with_suffix('.json')
            assert sha(BASE/r['input'])==r['input_hash'] and sha(path)==r['receipt']
            return read(path)['camera']
        def describe(c):
            return camera_seam([k['camera_world']for k in c],[k['lens_mm']for k in c])
        starts=OLD[s-1]+f-3
        before=prior()[starts:starts+6]
        after=newer[starts:starts+6] if newer else before
        assert len(after)==6 and all(k['scene']==s for k in after)
        old_pose=list(map(source,before))
        current=list(map(source,after))
        discrepancy={k:float(np.max(np.abs(np.subtract([o[k]for o in old_pose],[n[k]for n in current]))))
                     for k in ['camera_world','lens_mm']}
        report=dict(before=describe(old_pose),actual=describe(current),changes=discrepancy,
            old=[str(a['input'])for a in before],current=[str(a['input'])for a in after])
        result[str(s)+'-'+str(f)]=report
        print(s,f,round(report['actual']['tangent_cosine']or 0.,6),discrepancy)
    dest=root or OUT/'baseline'
    dump(dest/'internal.json',result)
    return result

if __name__=='__main__':
    proof()
    analyze(book(*sys.argv[1:])if len(sys.argv)>1 else None)
