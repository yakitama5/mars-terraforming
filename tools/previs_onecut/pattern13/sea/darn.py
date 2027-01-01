"""帆の補修布。地の布と全く同じ形状キーを持つ巻き縁、針目と毛羽。"""
import numpy as np
import rigging


def seams(grid,base,insert,key):
    rng = np.random.default_rng(1631+key)
    sel = np.r_[grid[0,:],grid[1:,-1],grid[-1,-2::-1],grid[-2:0:-1,0],grid[0,0]]
    bias = rigging.hemp(.915,True)
    light = rigging.hemp(3.17)
    tar = rigging.hemp(.47)
    pts = base[sel]
    # 同じ頂点まで戻った最後の針穴で閉じる。裏の縫い代に沈む部分も立体。
    t = np.diff(pts,axis=0)
    lengths = np.cumsum(np.r_[0.,np.linalg.norm(t,axis=1)])
    phase = np.linspace(0.,float(lengths[-1]),int(lengths[-1]/.0049)+1)
    idx = np.clip(np.searchsorted(lengths,phase),1,len(sel)-1)
    fac = ((phase-lengths[idx-1])/(lengths[idx]-lengths[idx-1]))[:,None]
    q = sel[idx]
    # 各縫目は最も近い親頂点に追従。短い区間だけ接線方向へ補間して並べる。
    points = pts[idx-1]+fac*(pts[idx]-pts[idx-1])
    navel = points-base[q]
    tangent = np.gradient(points,axis=0)
    normal = np.array((.0,-1.,.0))
    inward = np.cross(tangent,normal)
    inward /= np.maximum(.00001,np.linalg.norm(inward,axis=-1,keepdims=True))
    fold = .00086*np.cos(phase*113.7)+.00067*np.sin(phase*184.)
    theta = np.linspace(.0,2.*np.pi,8)[None,:]
    def roll(label,size,inset,height,material):
        path = navel+(inward.T*inset).T
        path[:,1] -= height+fold
        ring = inward[:,None,:]*(size*np.sin(theta))[...,None]+normal[None,None,:]*(size*np.cos(theta))[...,None]
        insert(label,q,ring+path[:,None,:],material)
    roll("Mending • hem",.0068,.003,.0101,bias)
    roll("Mending • doubled cloth",.0055,.014,.0128,tar)
    cadence = phase*2.*np.pi/.054+.14*np.sin(phase*51.)
    roll("Mending • saddle stitch",.0042,.0135+.0174*np.sin(cadence),.0177+.0082*np.cos(cadence),light)
    roll("Mending • binding",.0032,-.0073+.0047*np.cos(cadence),.009+.0038*np.sin(cadence),bias)
    # 食い込んだ針目の脇で一本ずつほつれる麻。
    for spot in rng.choice(len(phase)-10,15,replace=False):
        span = slice(spot,spot+6)
        drift = np.linspace(.0,.023,6)
        plume = (inward[span].T*(-drift+.003)).T
        plume[:,1] -= .012+np.sin(drift*124.)*.003
        loop = (inward[span,None,:]*np.sin(theta)[...,None]+normal[None,None,:]*np.cos(theta)[...,None])*.0017
        insert("Mending • lint",q[span],loop+(navel[span]+plume)[:,None,:],bias)
