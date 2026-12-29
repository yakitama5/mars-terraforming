"""有限の出口から出る噴流の横断面。半径方向の移動と速度分散を別々に扱う。"""

def distribution(s,d,r2,texture):
    add,mul=s.add,s.mul
    def square(q):return mul(q,q)
    def div(x,y):return s.calc('DIVIDE',x,y)
    def positive(x):return s.calc('MAXIMUM',0.,x)
    def decay(x):return s.calc('EXPONENT',mul(-1.,x))
    u=positive(d)
    bore=s.range(d,-1.351,0.,.425,1.)
    def aperture(amplitude,radius,angle,speed,k):
        # 円盤を横切る有限の放射分布。縁で値と勾配が0、面積積分はπ×振幅。
        area=add(square(add(mul(bore,radius),mul(angle,u))),square(mul(speed,u)))
        roll=positive(add(1.,mul(-1.,div(r2,area))))
        return mul(mul(div(3.*amplitude,area),square(roll)),decay(mul(k,u)))
    # 内壁側に残る光と、速度の向きが分布する粒を別に評価する。
    fire=aperture(.085,.422,.262,.256,3.41)
    beam=aperture(.193,.506,.113,.296,.396)
    halo=aperture(.071,1.036,.411,.561,.558)
    wall=s.range(r2,.028,.184,1.,.035)
    lip=s.range(d,-.17,.729,0.,1.)
    neck=add(wall,mul(add(1.,mul(-1.,wall)),lip))
    return mul(neck,fire),mul(neck,mul(beam,texture)),mul(neck,mul(halo,texture))


if __name__=='__main__':
    import verify
    from by_radius import measure
    from freejet import distribution as older
    for kernel in (older, distribution):
        verify.distribution=kernel
        assert verify.verify()['changed']==289
        for d in (0.,.25,.5,1.,1.5,2.,3.,4.,6.,9.):
            print(kernel.__module__,d,*(round(x,5)for x in measure(verify.profile,d,rmax=6.0,n=200)))
