"""高地の外へ連なる古い衝突盆地。月面上のkm座標を全解像度で共有する。"""
import numpy as np


def ramp(a,b,x):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)


def pitted(points):
    # 月の半球を見渡すときはLROCの濃淡、上空からは同じ起伏の明暗でつなぐ。
    # 画面中央の新しい段丘よりは浅く、大きな衝突とその間の小さな凹地を重ねる。
    cells=[]
    for spacing,age,portion,twist,seed in [
            (86.4,.56,.42,.182,34886),(44.7,.63,.46,-.516,8962),
            (28.5,.71,.51,.933,5974),(15.3,.78,.48,-.314,8602),
            (7.76,.67,.41,-.316,48782),(3.15,.54,.36,-.719,8612)]:
        table=np.random.default_rng(seed).random((128,128,9),dtype='f')
        cells.append((np.float32(spacing),age,portion,np.cos(twist)/spacing,
                      np.sin(twist)/spacing,table))
    for begin in range(0,len(points),262144):
        xyz=points[begin:begin+262144]
        radius=np.hypot(xyz[:,0]-83.,xyz[:,1]+38.)
        region=np.flatnonzero((radius>49.)&(radius<1509.))
        if not len(region):
            continue
        x,y,z=xyz[region].T
        r=radius[region]
        # 遠方にも広い浅い盆地を残す。細かな崩落は頂点間隔が狭い手前だけにする。
        edge=ramp(1509.,467.,r)
        # 海側には古く侵食された輪を薄く残す。既存の周辺地形の高低差を保存する。
        high=z-np.sqrt(1737.**2-x*x-y*y)
        # 海でも既存の標高差を残し、遠い斜面を一様にしない。広い盆地の明暗は元のまま。
        rim=ramp(68.,167.,r)*ramp(942.,356.,r)
        xyz[region,2]+=rim*1.283*np.tanh(high/3.114)
        edge*=.781+.219*ramp(-2.183,-.584,high)
        strain=x*.731+y*.373
        ground=np.sin(strain*.73)+.62*np.sin(.865*y-.59*x)
        for k,(gap,age,portion,c,s,table) in enumerate(cells):
            # 粗い輪に対して小さすぎる起伏は描かず、格子の外周で連続的に落とす。
            limit=(1509.,1321.,1099.,824.,461.,193.)[k]
            # 内側の加重は49 kmから始まる。大きな輪も必ず加重ゼロの側から刻む。
            sel=np.flatnonzero(r<limit)
            if not len(sel):
                continue
            px,py=x[sel],y[sel]
            a=px*np.float32(c)+py*np.float32(s)+32.83
            b=py*np.float32(c)-px*np.float32(s)+83.33
            i,j=np.floor(a).astype('i'),np.floor(b).astype('i')
            ta,tb=a-i,b-j
            seed=table[i%128,j%128]
            active=np.flatnonzero(seed[:,0]<portion)
            idx=sel[active]
            pick=seed[active].T
            width=.084+.236*pick[1]**1.43
            u=(ta[active]-(.5+(pick[2]-.5)*(.93-2.49*width)))/width
            v=(tb[active]-(.5+(pick[3]-.5)*(.93-2.49*width)))/width
            hit=np.flatnonzero(u*u+v*v<3.68)
            idx=idx[hit]
            if not len(idx):
                continue
            radius_km=width[hit]*gap
            h=pick[4:,hit]
            angle=np.arctan2(v[hit],u[hit])+h[0]*5.965
            d=np.hypot(u[hit],v[hit])
            d*=1.+.024*np.sin(angle*5.+d)+.033*np.cos(angle*2.+h[3])+.0047*ground[idx]
            fault=.0092*np.cos(15.*angle+.497*d)+.0032*np.cos(31.*angle+.474*ground[idx])
            # 縁の風化と明暗側の崩落を小さな穴にもつなげる。見えない寸法の段は作らない。
            joint=np.sin(3.*angle+h[2]*5.381)+.438*np.cos(7.*angle+.327*ground[idx])
            mature=ramp(2.2,10.2,radius_km)*ramp(517.,166.,r[idx])
            strata=(.0141*joint+fault+.0065*ground[idx])*mature
            d+=strata*ramp(.316,.814,d)
            bowl=np.maximum(0.,1.-d*d)**1.226
            wall=np.exp(-((d-1.+fault)/(.117+.083*h[3]))**2)
            shelf=ramp(.84,.761,d+.022*np.sin(5.*angle)+fault)
            summit=np.exp(-((d-.057)**2)/.029)
            local=age*(1.-.148*ramp(644.,235.,r[idx]))*(.543+.692*h[1])*(.91+.164*np.sin(4.*angle+6.*h[2])*ramp(.46,.88,d))
            skirt=ramp(.942,.762,d+.021*joint)*ramp(.473,.571,d)
            apron=ramp(.928,1.038,d)*ramp(1.195,1.041,d)
            breach=ramp(-.37,1.143,joint+.239*ground[idx])
            relief=(.043*wall-.243*bowl-.055*shelf+.027*summit*ramp(3.,13.,radius_km))
            relief+=mature*((.018*skirt-.023*wall)*breach+.0086*skirt*np.sin(
                     angle*12.+4.9*d+.23*ground[idx])+.0094*apron*(1.+.61*joint))
            weight=edge[idx]*ramp(limit,.582*limit,r[idx])*ramp(49.,92.,r[idx])*ramp(1.223,1.099,d)
            xyz[region[idx],2]+=local*radius_km**.937*relief*weight
