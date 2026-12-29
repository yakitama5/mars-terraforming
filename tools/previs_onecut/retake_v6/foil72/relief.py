"""機体に固定した銀箔の展開図。単位は原型の m、左端と右端は同じ母線。"""
import numpy as np

W, H = 1536, 600
CIRC = 4*np.pi


def smooth(x):
    t = np.clip(x, 0., 1.)
    return t*t*(3-2*t)


def atlas():
    rng = np.random.default_rng(628)
    rand = rng.uniform
    du, dz = CIRC/W, 5/H
    height = np.zeros((H, W))

    def ridge(u, z, x, y, width, lift, kink, bias):
        # 折り目の長手・幅方向。端では幅も高さも消え、山の左右で勾配を変える。
        pad = width*2+abs(kink)
        i = np.arange(np.floor((min(u,x)-pad)/du), np.ceil((max(u,x)+pad)/du), dtype=int)
        j = np.arange(max(0,int((min(z,y)-pad)/dz)), min(H,int((max(z,y)+pad)/dz)+1))
        a, b = x-u, y-z
        p, q = (i+.5)*du-u, (j[:,None]+.5)*dz-z
        t = (a*p+b*q)/(a*a+b*b)
        d = (a*q-b*p)/np.hypot(a,b)
        bend = np.interp(t, [0,.29,.63,1], [0,kink,-.24*kink,0])
        taper = smooth(t/.26)*smooth((1-t)/.58)
        r = (d-bend)/(width*(.18+.82*np.sqrt(taper)))
        s = r/np.where(r>0,1+bias,1-bias)
        # 薄い曲げ半径を残す。折れの肩は直線に近く、裾ではなだらかに張りへ戻る。
        profile = np.maximum(0., 1.-np.sqrt(s*s+.003))**1.35
        height[np.ix_(j,i%W)] += lift*taper*profile

    # 翼座の間に張る二枚。各面の余りは別方向へ逃がす。
    for root in (0., CIRC/2):
        def pleat(u,z,x,y,w,l,k,b):
            ridge(root+u,z,root+x,y,w,l,k,b)

        # 斜めの面のうねりと、途中で分かれる重ね代。
        pleat(.35,1.85,3.7,4.58,.59,.038,-.18,.32)
        pleat(4.98,.08,2.46,2.94,.49,-.032,.19,-.22)
        pleat(1.1,5.15,2.28,2.02,.29,.061,-.105,.43)
        pleat(1.61,3.73,3.21,2.81,.21,-.037,.102,-.38)
        pleat(1.83,3.26,.49,2.09,.24,-.034,-.068,.39)
        pleat(.32,2.23,2.83,2.65,.26,.044,.091,.45)
        pleat(3.44,-.36,3.97,2.37,.31,-.054,.107,-.48)
        pleat(3.72,1.21,4.91,2.75,.18,.028,.073,.4)
        pleat(5.16,5.21,4.44,2.81,.23,.045,-.123,-.36)
        pleat(5.64,2.08,4.02,3.84,.28,.04,.133,.51)
        pleat(1.54,-.22,2.97,1.83,.21,.033,-.081,-.42)
        # 局所的に寄った金帯の端。押さえの間は静かな面として空ける。
        for at in (.3,1.34,2.78,3.33,4.98,5.69):
            at += rand(-.2,.2)
            for angle in np.sort(rand(-1.12,1.12,rng.integers(3,7))):
                width = rand(.075,.165)
                pleat(at+rand(-.1,.1),5.1,at+angle,rand(3.43,4.57),
                      width,width*rand(.11,.24)*rng.choice([-1,1]),rand(-.07,.07),rand(-.5,.5))
        # 両側の翼取付座。軸沿いの線を避け、固定点の前後から円周へ開く。
        for sign in (-1,1):
            for offset in (-1.56,-.91,-.49,.18,.63,1.24,1.87):
                w = rand(.104,.22)
                pleat(sign*.07,2.13+rand(-.49,.49),sign*rand(.8,1.94),2.13+offset,
                      w,w*rand(.15,.25)*rng.choice([-1,1]),rand(-.086,.086),rand(-.49,.49))

    # 前方の環と翼座の間で、かぶせの端を短く折り戻す。金帯側まで延ばさない。
    ridge(7.53,2.17,8.59,1.98,.174,-.051,.079,.24)
    ridge(7.71,2.25,8.47,2.93,.146,-.044,.041,-.26)
    ridge(8.09,2.66,8.55,2.36,.108,.023,-.034,.33)

    # 前方で谷を折り返す。左肩の短い急斜面と右の長い張りを一枚でつなぐ。
    arc = (np.arange(W)+.5)*du
    axial = (np.arange(H)[:,None]+.5)*dz
    seam = np.interp(arc, [8.05,8.32,8.82], [2.111,2.037,2.265])
    envelope = smooth((arc-8.05)/.23)*smooth((8.82-arc)/.31)
    distance = axial-seam
    width = np.where(distance>0,.134,.208)*(.2+.8*np.sqrt(envelope))
    section = np.maximum(0.,1-np.hypot(distance/width,.047))
    height -= .077*envelope*section**1.13

    # 周方向は周期境界。法線の接線成分と、折った内側の遮蔽を同じ高さから求める。
    u = (np.roll(height,1,axis=1)-np.roll(height,-1,axis=1))/(2*du)
    z = -np.gradient(height,dz,axis=0)
    data = np.ones((H,W,4),np.float32)
    data[:,:,:2] = .5+.5*np.tanh(np.stack((u,z),axis=2))
    data[:,:,2] = smooth(-height/.046)
    return data
