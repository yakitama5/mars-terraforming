"""光学転換の効果音。素材にない小さな接触と摩擦を非周期の励振と減衰で作る。"""
import numpy as np
from clock9 import RATE
from foley import tone,ramp,rms


def reflection(x,wet,delay):
    """窓石と天井からの短い初期反射。前後の別の動作を濁さない。"""
    both=np.column_stack((x,x))
    for c,times in enumerate(((.0071,.0129,.0188,.0361,.0566,.1041),
                              (.0066,.0141,.0211,.0337,.0653,.1018))):
        for t,gain in zip(times,(.388,.276,.241,-.158,.119,.072)):
            shift=round(t*delay*RATE)
            both[shift:,c]+=x[:-shift]*(wet*gain)
    return both


def excitation(rng,n,hit):
    pulses=np.zeros(n)
    for start,strength,spread in hit:
        a,b=round(RATE*start),round(RATE*(start+spread))
        b=min(n,b)
        if b<=a:continue
        ring=np.linspace(0.,1.,b-a)
        puncture=rng.standard_normal(b-a)*np.exp(-6.21*ring)*ramp(35.*ring)
        pulses[a:b]+=strength*puncture
    return pulses


def surface(rng,n):
    src=rng.normal(size=n)
    return src


def turn(frame,forward):
    """window.mount.trim の指が送った角度。ずらした時刻で行き止まりのためを作る。"""
    span,wait,coast,ramp,angle=(18.,0.,1.8,3.65,35.6) if forward else (12.,1.12,0.,3.1,35.6*(1.-.461))
    t=frame-wait
    d=span-wait-coast
    def step(x):
        u=np.clip(x/ramp,0.,1.)
        return ramp*u**3*(1.-.5*u)+np.maximum(0.,x-ramp)
    shift=(step(t)-step(t-d+ramp))/(d-ramp)
    u=np.clip(frame/span,0.,1.)
    return .979*np.clip(shift,0.,1.)+.021*u*u*(3.-2.*u),angle


def cloth(g):
    """bench.action.polishing の布の圧点を再生。研磨皿上の相対位置を m で返す。"""
    def ease(a,b):
        u=np.clip((g-a)/(b-a),0.,1.)
        return u**3*(10.+u*(-15.+6.*u))
    f=g-1902.
    a=.311*f+.24*np.sin(.137*f)
    def smooth(a,b):
        u=np.clip((g-a)/(b-a),0.,1.)
        return u*u*(3.-2.*u)
    a+=7.58*(smooth(1904.,1948.)-smooth(1949.,1990.))
    drive=ease(1905.,1923.)-ease(1946.,1951.)
    a-=.097*drive*np.sin(2.*a)
    r=.0093+.0021*np.sin(.149*f-.371)
    x=-.0125+r*np.cos(a)-.00461*ease(1905.,1922.)
    y=.77*r*np.sin(a)+.0069*ease(1907.,1926.)
    stroke=ease(1901.,1912.)-ease(1947.,1955.)
    x+=stroke*(.00057+.00182*np.sin(a))
    y+=stroke*(.00387*np.sin(a)-.00371)
    reach=ease(1905.,1923.)-ease(1944.,1950.)
    x+=(-.00745+(.0185+.00081*np.sin(.149*f-.371))*np.cos(a)+.00109*np.sin(a)-x)*reach
    y+=(.00237+.00948*np.sin(a)-y)*reach
    return a,x,y


def slide(g):
    """G1534から指針に当たるまでの人差し指の角度。盤の鉛直下方を0度とする。"""
    from sea.latitude import ELEVATION
    def remaining(begin,end):
        x=np.clip((g-begin)/(end-begin),0.,1.)
        return 1.-x*x*(3.-2.*x)
    # 左手の基準角と、握りの中心軸から末節までの偏角。寸法はmm。
    stop=.20467-ELEVATION-.058+.226-.244+np.arctan2(-1.3,89.91)
    return np.rad2deg(stop+.244*remaining(1536.,1546.)+.352*remaining(1534.,1545.)
                      -.226*remaining(1523.,1536.))


def contact(n,g,material):
    rng=np.random.default_rng(970000+g)
    t=np.arange(n)/RATE
    def static(n,lo,hi):
        return tone(surface(rng,n)[:,None],lo,hi)[:,0]

    if material in ('advance','settle'):
        # window.mount.trim の行きと戻り。止まり際に金具を打ち鳴らさず、
        # 摺動速度に沿う革の低い擦れ、送りねじのかすかな粒と指の制動を重ねる。
        forward=material=='advance'
        fraction,angle=turn(t*30.,forward)
        speed=np.maximum(0.,np.gradient(fraction))
        speed/=speed.max()
        slow=static(n,16.,81.)
        drag=static(n,112.,657.)
        skin=static(n,722.,2387.)
        fine=static(n,2634.,4893.)
        friction=(.69*drag+.366*skin+.11*fine)*np.clip(1.+.147*slow/rms(slow),.32,1.6)
        times=np.interp(rng.random(round(2.73*angle)),fraction,t)
        grains=excitation(rng,n,[(at,rng.uniform(.1,.32),rng.uniform(.0012,.0065))
                                 for at in times])
        teeth=tone(grains[:,None],713.,3658.)[:,0]
        film=.444 if forward else .326
        # 緩い革の上で指に引っかかる送りねじ。止める間際に力を抜き、
        # 戻す音は新たな打音を立てず、短い微動を二つだけ残す。
        points=[(.182,.37,.0087),(.231,.58,.0131),(.376,.41,.0074),(.452,.55,.0055)]
        if not forward:points=[(.127,.43,.0093),(.211,.561,.0067)]
        bind=excitation(rng,n,points)
        bite=tone(bind[:,None],697.,2387.)[:,0]+.31*tone(bind[:,None],2423.,4217.)[:,0]
        rub=friction+.512*teeth
        roughness=.143 if forward else .105
        sliding=(rub+roughness*bite*rms(rub)/rms(bite))*speed**.806
        return reflection(sliding,film,.604)

    if material=='index':
        # 盤面の1度刻みを実際に横切る速さで擦れを作り、5度ごとの刻みを少し立てる。
        scores=slide(g+t*30.)
        speed=np.abs(np.gradient(scores))
        speed/=speed.max()
        residue=np.abs(scores-np.round(scores))
        rub=static(n,691,2883)+.168*static(n,3368,6934)
        heavy=np.remainder(np.round(scores),5.)==0.
        grain=speed**.83*(.42+(.49+.23*heavy)*np.exp(-np.square(residue/.172)))
        # 左手が裏指針を押さえるG1546で一度だけ響かせる。
        strike=(1546-g)/30.+.003
        click=excitation(rng,n,[(strike,.304,.0121),(strike+.021,.095,.0074)])
        mechanical=tone(click[:,None],824,5136)[:,0]
        support=static(n,159,1183)*np.exp(-np.square((t-strike-.008)/.016))
        return reflection(.147*rub*grain+1.87*mechanical+.374*support,.217,.482)

    if material=='meniscus':
        # 湿った砂床からガラスの縁が離れる。片側から空気が薄く入り、
        # 最後の粒が離れるG1961だけ圧が抜ける。下受けへの着座とは音色を分ける。
        loose=(1961-g)/30.
        slow=static(n,38.,111.)
        fine=static(n,1240.,5510.)
        shear=static(n,296.,1877.)
        drag=np.exp(-np.square((t-loose+.097)/.074))
        d=t-loose
        body=static(n,138.,496.)*np.exp(-np.square((d-.003)/.010))
        grit=excitation(rng,n,[(loose+c,w,q) for c,w,q in
            ((-.117,.212,.015),(-.059,.284,.012),(-.028,.36,.024),(-.014,.196,.011),
             (.002,.66,.012),(.010,.34,.005),(.027,.18,.004))])
        grains=tone(grit[:,None],759.,3760.)[:,0]
        film=(.076*shear+.024*fine)*drag*(1.+.22*slow/rms(slow))
        air=shear*np.exp(-np.square((d+.013)/.029))
        return reflection(film+2.38*body+1.12*grains+.134*air,.274,.62)

    if material=='wick':
        # 風で油面が揺れるときの小さな音。破裂音を個別に散らし、薪の火ほど大きくしない。
        wind=static(n,.73,3.46)
        flare=static(n,7,24)
        speed=1.+.127*wind/rms(wind)+.031*flare/rms(flare)
        x=static(n,87,522)*speed+.196*static(n,648,3571)*np.square(.5+.5*speed)
        hits=[(rng.uniform(.012,t[-1]-.024),rng.uniform(.31,.87),rng.uniform(.007,.023))
              for _ in range(round(t[-1]*3.04))]
        taps=excitation(rng,n,hits)
        return reflection(x+.319*taps,.26,.51)

    if material in ('finger','lift'):
        # 指腹とガラスの短い摩擦。革から離れるときは、親指とほかの指の時差を残す。
        contact_points=((.051,.36,.039),(.115,.69,.049),(.171,.27,.021))
        if material=='lift':
            # G2211で親指が離れ始め、G2214で示指が最後の飾り縁を離れる。
            contact_points=((.052,.323,.025),(.089,.16,.031),(.139,.702,.026),
                            (.171,.513,.031),(.219,.303,.023),(.284,.127,.039))
        env=sum(w*np.exp(-((t-c)/s)**2) for c,w,s in contact_points)
        press=static(n,16,83)
        noise=static(n,240,1193)+.26*static(n,1763,5610)
        gliss=env*(1.+.285*press/rms(press))*noise
        if material=='finger':
            taps=excitation(rng,n,[(.071,.098,.0063),(.130,.036,.0051)])
            gliss+=tone(taps[:,None],560,5300)[:,0]
        return reflection(gliss,.43,.674)

    if material in ('wool','leather'):
        # 毛織物は擦れ始めの薄い裏地、接眼筒は低速で革がひっかかる粒を使い分ける。
        u=t/t[-1]
        pressure=static(n,4,17)
        strength=static(n,21,96)
        r=pressure/rms(pressure)
        a=strength/rms(strength)
        env=np.zeros(n)
        if material=='wool':
            for _ in range(rng.integers(3,7)):
                c=rng.uniform(.092,.85)
                width=rng.uniform(.048,.211)
                env+=np.exp(-np.square((u-c)/width))*rng.uniform(.24,1.)
            low=static(n,133,763)*1.21
            hiss=static(n,1751,7071)*rng.uniform(.13,.47)
            fold=static(n,730,1831)*rng.uniform(.46,.89)
            x=env*(1.+.17*r+.155*a)*(low+hiss+fold)
        else:
            push=.9*np.exp(-np.square((u-.41)/.207))
            stop=.77*np.exp(-np.square((u-.731)/.071))
            env=.14+push+stop
            sand=static(n,313,2181)
            grain=static(n,1810,6624)*(.14+.031*a)
            drag=static(n,78,489)
            knots=excitation(rng,n,[(rng.uniform(.013,t[-1]-.02),rng.uniform(.29,.73),
                                      rng.uniform(.003,.018)) for _ in range(87)])
            x=env*((.62*sand+.48*drag+grain)*(.77+.218*r+.082*a)+.51*knots)
        return reflection(x,.46,.703)

    if material=='slurry':
        # bench.action.polishing と同じ経過時間、振幅、角速度で研磨布を動かす。
        stamp=g+t*30.
        a,x,y=cloth(stamp)
        v=RATE*np.hypot(np.gradient(x),np.gradient(y))
        slip=v/v.mean()
        pressure=slip**.85*(.866+.136*np.cos(a+.832)+.063*np.cos(a*2.-.24))
        tugs=static(n,19.,97.)
        p=np.maximum(.0,pressure*(1.+.16*tugs/rms(tugs)))
        fine=static(n,1900.,6120.)
        coarse=static(n,383.,2220.)
        grit=rng.uniform(size=n)
        grit=np.where(grit<.0082*slip,rng.normal(size=n),0.)
        grit=tone(grit[:,None],610.,5690.)[:,0]
        d=static(n,52.,519.)
        bed=.287*coarse+.369*fine+1.19*grit+.334*d
        # 随時ほどける研磨粒。布を持ち上げる前後に擦過の反復を止める。
        turns=np.cumsum(slip*(.78+.17*tugs/rms(tugs)))
        q=np.floor(turns/197).astype('i')
        knots=rng.standard_normal(q.max()+1)[q]
        chips=excitation(rng,n,[(rng.uniform(.0,t[-1]),rng.random()**2,
                  rng.uniform(.0024,.0181)) for _ in range(431)])
        stick=tone(chips[:,None],777.,6674.)[:,0]
        # 布が浮いた後の素早い手の移動で新しい音を起こさず、初期反射だけを残す。
        p*=ramp((1949.-stamp)/2.4)
        x=p*(bed*(.871+.122*knots)+.622*stick)
        return reflection(x,.76,1.)

    # 同じ真鍮でも吊環、角度尺、筒で容積・厚み・制動が異なる。基音を保たない。
    bodies={
        'foot':([93,178,409,867,1889],[(.015,.67,.027),(.032,1.,.039),(.078,.29,.028)],.34,.487),
        'loop':([773,1291,2188,3271,5331],[(.017,1.,.004),(.058,.41,.006),(.087,.29,.007)],.45,1.),
        'pivot':([316,667,1363,2537,3951],[(.016,1.,.007),(.071,.69,.011)],.41,.5),
        'grindstone':([225,837,1901,3631,5637],[(.016,.613,.004),(.039,1.,.009),(.064,.38,.006)],.84,.42),
        'cell':([263,882,1736,3938,6413],[(.006,.45,.0041),(.019,1.,.0042),(.033,.172,.0062)],.71,.728),
        'bevel':([391,1393,2281,4423,6998],[(.021,.716,.0033),(.067,.24,.0081)],.72,1.22),
        'brake':([202,633,1219,1729,3183],[(.009,1.,.019),(.041,.54,.014),(.068,.28,.009)],.74,.42),
    }
    modes,hits,wet,decay=bodies[material]
    grains=excitation(rng,n,hits)
    # 強い単振動は使わない。乾いた微衝撃、擦過音、帯域ごとの短い拡散反射。
    ir=np.zeros(n)
    for level,hz in zip((.91,1.,.84,.817,.549),modes):
        r=hz*rng.uniform(.853,1.21)
        damping=(116.+.00384*r)*rng.uniform(.65,1.2)/decay
        if material=='foot':damping*=.277
        mode=static(n,.499*r,1.759*r)*np.exp(-damping*t)
        ir+=level*mode/max(.0001,np.linalg.norm(mode))
    ir/=np.linalg.norm(ir)
    x=np.fft.irfft(np.fft.rfft(grains,n*2)*np.fft.rfft(ir,n*2),n*2)[:n]
    scuff=static(n,modes[0]*.53,modes[3]*1.34)
    fall=ramp(t/.013)*np.exp(-t*(11. if material=='brake' else 18.7))
    rough=.323 if material in ('brake','foot') else .112
    x=.69*x+.64*grains+rough*scuff*fall
    return reflection(x,wet,1. if g>1700 else .627)
