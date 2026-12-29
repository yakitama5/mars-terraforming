"""肘の屈曲時に圧縮される方向の長さを一部戻す。"""
import numpy as np

def ease(t):
    v=np.clip(t,0.,1.)
    return v*v*(3-2*v)

def masks(p):
    # 内側の稜線を挟み、左右の皮膚を逆向きに逃がす。
    weight=ease((1.-np.linalg.norm((p-[7,-180,664])/[59,53,59],axis=1))/.49)
    u=p-[9,-184,663]
    a=weight*np.tanh(u@[.52,.73,.42]/16)
    b=weight*np.tanh(u@[.86,.48,.17]/16)
    return a,b

def motion(t):
    a=np.array([-.67,-.72,-.12])*3.1*ease((t-691.25)/1.25)*ease((695.-t)/1.25)
    t=min(t,1429.-t)
    b=np.array([np.interp(t,[698,700,702,703.5,705,707,710],[-.68,-.58,-.17,-.07,-.11,-.31,-.7]),
                np.interp(t,[698,701,705,710],[-.72,-.62,-.55,-.34]),
                np.interp(t,[698,700,702,705,707,710],[.05,.46,.79,.83,.83,.63])])
    b*=8.6*ease((t-697)/3)*ease((712.-t)/5)
    return a,b
