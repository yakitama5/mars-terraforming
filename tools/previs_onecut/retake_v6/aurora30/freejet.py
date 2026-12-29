"""真空へ広がる流束。種ごとに広がりと放射の減衰を与え、絞りを出たところで内壁が見えるようにする。"""
# 係数、基準半径、軸に沿う拡がり、放射減衰。単位は機体座標の m。
TERMS=((.085,.253,.243,3.41),(.071,.279,.134,.548),(.142,.375,.251,.332),(.051,.772,.437,.522))

def distribution(s,d,r2,texture):
    pos=s.calc('MAXIMUM',0.,d)
    throat=s.range(d,-1.351,0.,.425,1.)
    lip=s.range(d,-.17,.729,0.,1.)
    # 円筒状に見える中心の流束を短くし、内側と外ほど速度が違う三成分をつなぐ。
    def expand(term):
        p,r,a,k=term
        w=s.add(s.mul(r,throat),s.mul(a,pos))
        area=s.mul(w,w)
        rate=s.add(s.calc('DIVIDE',r2,area),s.mul(k,pos))
        return s.mul(s.calc('EXPONENT',s.mul(-1.,rate)),s.calc('DIVIDE',p,area))
    # 内側を通る光は金属の内壁に近づくほど落ち、出口の縁から自由に散る。
    cutoff=s.range(r2,.028,.184,1.,.035)
    neck=s.add(cutoff,s.mul(s.add(1.,s.mul(-1.,cutoff)),lip))
    fire,core,body,edge=[expand(term)for term in TERMS]
    blue=s.add(core,body)
    return s.mul(neck,fire),s.mul(neck,s.mul(blue,texture)),s.mul(neck,s.mul(edge,texture))

if __name__=='__main__':
    import verify
    from section import cross_section
    verify.distribution=distribution
    print('総数',verify.verify()['changed'])
    previous=[(.137,.241,.157,2.57),(.139,.207,.047,.327),(.058,.442,.247,.446),(.034,.89,.346,.535)]
    for d in (0.,.5,1.,1.5,2.,3.,5.,6.,9.,12.):
        print(d,tuple(round(x,4)for x in (*cross_section(previous,d),*cross_section(TERMS,d))))
