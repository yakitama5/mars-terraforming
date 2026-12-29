"""F155まで・F210から overhead と同一。F194の手の前後を解いてから寄る。"""
import numpy as np
import orbit
import overhead


def design(base):
    take=overhead.design(base)
    rows=np.c_[take.x,take.y]
    a,b=[list(take.x).index(f)for f in [155,210]]
    curve=orbit.Curve([
      *rows[:a+1],
      (165,-.54,1.039,.29,.145,-.127,-1.17),
      (177,-.79,1.026,.265,.174,-.122,-1.72),
      (188,-1.43,1.011,.245,.201,-.103,-1.83),
      (194,-1.71,.973,.235,.211,-.095,-1.77),
      (200,-2.96,.896,.217,.213,-.105,-1.79),
      (206,-4.32,.793,.193,.204,-.117,-1.61),
      *rows[b:]],
      {t:take.v[i] for i,t in enumerate(take.x) if t<=155 or t>=210})
    return curve
