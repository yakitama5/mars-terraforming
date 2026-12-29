"""圧力の整う前後は、薄膜を切る位相と放水軌道の切り替えを分ける。"""
import numpy as np
import flow


def at(f,old):
    """放水開始時の古い流線を新しい流線まで押し出して配管に横切らせない。"""
    new,coverage=flow.sheet(f,old)
    # F111以前は圧力が低かったときに放出された部分が残る。
    # 先に末端を粒化してから、今の水圧で出た流線だけを飛行軌道に合わせる。
    w=flow.smooth((f-111.)/14.)*flow.smooth((359.-f)/28.)
    if not w:return old,coverage
    if w==1.:return new,coverage
    return old+(new-old)*w,coverage


def expose(f,fan):
    def sample(t):return at(t,fan.mesh(t+97.))
    p,c=sample(f)
    # 前後の測定間隔は1コマ。spray.stream が秒速から1コマ分に変換する。
    v=flow.FPS*(sample(f+.5)[0]-sample(f-.5)[0])
    assert p.shape==v.shape==(10*121*27,3) and c.shape==p.shape[:1]
    assert np.isfinite(p).all() and np.isfinite(v).all()
    assert np.min(c)>=0. and np.max(c)<=1.
    return p,v,c
