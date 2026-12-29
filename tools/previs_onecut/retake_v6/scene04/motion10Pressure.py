"""中央芯径1.05mm。紙面上に残る始端/終端の圧の勾配。単位mm。"""
import numpy as np
START,END=3.65,7.8
R0,R1=.64,.235
INK0,INK1=.72,.245
def ease(x):
    u=np.clip(x,0.,1.)
    return u*u*u*(10.+u*(-15.+6.*u))
def profile(along):
    a=ease(along/START)
    b=ease((along-(158.2-END))/END)
    def value(x,y):return (x+(1.-x)*a)*(1.+(y-1.)*b)
    return 1.05*value(R0,R1),value(INK0,INK1)
