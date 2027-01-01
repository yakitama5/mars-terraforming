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


def contact(n,g,material):
    rng=np.random.default_rng(970000+g)
    t=np.arange(n)/RATE
    def static(n,lo,hi):
        return tone(surface(rng,n)[:,None],lo,hi)[:,0]

    if material in ('advance','settle'):
        # window.mount.trim の行きと戻り。止まり際に金具を打ち鳴らさず、
        # 摺動速度に沿う革の低い擦れ、送りねじのかすかな粒と指の制動を重ねる。
        forward=material=='advance'
        duration=18. if forward else 12.
        u=np.clip(t*30./duration,0.,1.)
        speed=(4.*u*(1.-u))**2
        slow=static(n,16.,81.)
        drag=static(n,112.,657.)
        skin=static(n,722.,2387.)
        fine=static(n,2634.,4893.)
        friction=(.69*drag+.366*skin+.11*fine)*np.clip(1.+.147*slow/rms(slow),.32,1.6)
        grains=excitation(rng,n,[(rng.uniform(0.,duration/30.),rng.uniform(.1,.32),
                            rng.uniform(.0012,.0065)) for _ in range(78 if forward else 41)])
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
        # G1537〜1546に盤の外周をなぞり、最後に左の人差し指が針へ当たる。
        # watch.py の滑りと同じ三次曲線で刻みを通る。指を置いた真鍮はすぐに止まる。
        phase=np.clip(t*30./9.,0.,1.)
        distance=.119*phase*phase*(3.-2.*phase)
        speed=phase*(1.-phase)*4.
        scores=distance/np.deg2rad(1.)
        residue=np.abs(scores-np.round(scores))
        rub=static(n,691,2883)+.168*static(n,3368,6934)
        grain=speed**.83*(.42+.58*np.exp(-np.square(residue/.172)))
        click=excitation(rng,n,[(.295,.304,.0121),(.316,.095,.0074)])
        mechanical=tone(click[:,None],824,5136)[:,0]
        support=static(n,159,1183)*np.exp(-np.square((t-.303)/.016))
        return reflection(.147*rub*grain+1.87*mechanical+.374*support,.217,.482)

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
        f=g+t*30.-1902.
        a=.311*f+.24*np.sin(.137*f)
        r=.0093+.0021*np.sin(.149*f-.371)
        x,y=r*np.cos(a),.77*r*np.sin(a)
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
