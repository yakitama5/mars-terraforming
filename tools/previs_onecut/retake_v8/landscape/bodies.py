"""近い穂、人の肩、獣毛。飛んだ細い毛や籾は元の露光の色と輪郭で受ける。"""
import cv2 as cv
import numpy as np

from plain import U, V, vec, project, ease, blur
import plates as p
from take_shutter import START, END, SAVE


def exposure(t):
    if not START <= t.g <= END:
        return None, {}
    path = SAVE/f'{t.g:04}.npz'
    rec = p.read(path.with_suffix('.json'))
    assert rec['G']==t.g and rec['camera']==p.sha(p.record(t.g))
    assert all(v==p.sha(p.HERE/k) for k,v in rec['recipe'].items())
    assert rec['sha']==p.sha(path)
    with np.load(path,allow_pickle=False) as data:
        coverage = data['exposure']
    assert coverage.shape==(p.H,p.W,4,2)
    return coverage, dict(angles=rec['count'], path_px=rec['peak'], sweep_sha=rec['sha'])


def awn(t):
    """逆光の籾と芒。背後の面の影響を避けるため、接近した穂先の面だけを積分。"""
    m = (t.tag==4).astype('f')
    if not m.any():
        return np.zeros_like(t.bgr), {}
    # 先端に近いほど細く、反対側からの光を良く通す。
    r = t.rot
    height = (float(t.eye[2])+24. + t.d*((U-640.)*float(r[2, 0])/t.focal +
              (360.-V)*float(r[2, 1])/t.focal-float(r[2, 2])))
    flowers = m*ease(.18, .37, height).astype('f')
    edge = np.abs(t.key*2.-1.)
    backlit = blur(flowers*(1.-t.key*.7+.2*(1.-edge)), 1.26)
    seed = cv.dilate(flowers, cv.getStructuringElement(cv.MORPH_ELLIPSE, (3, 3)))
    stage = blur(seed, .95)
    stalk = blur(m, .85)
    # 毛の間の暗い籾を残し、薄い穂先の逆光を受ける面にだけ彩度と輝きを残す。
    lum = t.lum
    light = ease(56., 149., lum)
    spark = ease(1., 38., t.micro)
    golden = ease(12., 54., t.bgr[..., 2]-t.bgr[..., 0])
    window = (stage*.57+backlit*.43)*(.44+.56*golden)
    trans = window*(4.+light*21.+spark*31.)
    back = blur(trans, 3.6)
    delta = ((trans+.27*back)[..., None]*vec(.61, 1.09, 1.29)
             + (stalk*(light*11.+.26*t.micro-4.))[..., None]*vec(.97, 1.02, .96))
    weight = float(ease(731, 753, t.g)*(1.-ease(888, 903, t.g)))
    active = m>.1
    return delta*weight, dict(seed=int(active.sum()), distance=float(np.median(t.d[active])),
                               awns=float(np.mean(trans[active])), head_px=float(np.sum(flowers)))


def motion(t, center):
    """主面の代表点と走路から露光の広がりを概算。既存の演技の位置は変えない。"""
    g = t.g
    path = np.array([.165, .986, 0.])
    prev = p.read(p.record(g-1))['camera']
    nxt = p.read(p.record(g+1))['camera']
    lo = prev.get('stage', prev['frame'])
    hi = nxt.get('stage', nxt['frame'])
    before = project(center-(t.stage-lo)*.141*path, g-1)
    after = project(center+(hi-t.stage)*.141*path, g+1)
    return .25*np.abs(np.array(after[:2])-np.array(before[:2]))/np.sqrt(12.)


def envelope(t, tag, width, lamp, exposed=None):
    y, x = np.where(tag)
    d = float(np.median(t.d[y, x]))
    centre = t.eye + d*(t.rot@np.array([(x.mean()+.5-640.)/t.focal,
                                        (359.5-y.mean())/t.focal, -1.]))
    speed = motion(t, centre)
    coc = t.coc(d)*.25
    sigma = tuple(np.clip(np.hypot(speed, coc)+width, .68, 15.))
    matte = tag.astype('f')
    body = blur(matte, *sigma)
    key = blur(matte*t.key, *sigma)
    if exposed is not None:
        # 高速の指や槍先の稜線に、シャッター中央だけの光を残さない。
        ratio = float(ease(START, START+6, t.g)*(1.-ease(END-9, END, t.g)))
        focused = float(np.clip(np.hypot(speed.max()*.055, coc)+.68, .68, 3.))
        body *= 1.-ratio
        body += blur(exposed[...,0].astype('f'),focused)*(ratio/255.)
        key *= 1.-ratio
        key += blur(exposed[...,1].astype('f'),focused)*(ratio/255.)
    # 輪郭のうち光が入ってくる側の帯と、面の向きで拾うハイライト。
    v = t.rot.T@lamp
    axis = np.array([v[0], -v[1]])
    axis /= max(.01, np.linalg.norm(axis))
    aperture = np.clip(.051*t.focal/d, 2., 16.)*axis
    matrix = np.array([[1., 0., -aperture[0]], [0., 1., -aperture[1]]], 'f')
    inner = cv.warpAffine(body, matrix, (p.W,p.H), flags=cv.INTER_LINEAR)
    edge = np.maximum(0., body-inner)
    return body, edge, key, d


def animal(t, detail=True):
    mask = t.tag==6
    if not mask.any():
        return np.zeros_like(t.bgr), {}
    lamp = np.array(t.lamps['Actors • sunlight along the coat and shoulder'])
    body, edge, key, d = envelope(t, mask, 1.7, lamp)
    day = 1.-t.low
    r, g, b = t.bgr[..., 2], t.bgr[..., 1], t.bgr[..., 0]
    brown = ease(1., 29., r-b)*ease(179., 55., g)
    # 柔らかい毛の外縁はメッシュの外。色と毛筋が連続している所だけに延長。
    span = float(np.clip(.15*t.focal/d, 2., 22.))
    fringe = np.clip(blur(body, span)*1.84-body, 0., 1.)
    coat = np.minimum(1., body+.92*fringe*brown)
    beam = ease(17., 83., t.lum)
    patch = ease(7., 48., t.lum)
    relief = (t.grove*.185+t.micro*.105)*coat
    if not detail:
        relief *= 0.
    tint = ((.65*key+.35*beam*coat)*(6.+10.*patch) +
            (2.5*coat*beam + fringe*brown*8.))
    # 肩口の毛と背を横切る褐色の照り、薄暗い腹に残る青い空の反射。
    f = vec(.62, .98, 1.34)
    day_coat = ((tint+relief)[..., None]*f +
                (coat*(1.-beam))[..., None]*vec(4., .82, -.33))
    # 飛び込む瞬間に毛を淡い色へ飛ばさず、拡大した筋の陰を維持する。
    close = float(ease(885, 922, t.g)*(1.-ease(925, 940, t.g)))
    day_coat *= float(1.-.47*close)
    # 日没時は地平側の縁と、月に濡れる毛の2方向に受光を切り替える。
    gold = vec(.53, .97, 1.68)*(1.-t.night)+vec(1.42, 1.06, .72)*t.night
    shaft = (edge*(17.+22.*beam)+key*9.+coat*(2.4+7.*beam)+relief)
    evening = shaft[..., None]*gold
    delta = day*day_coat+t.low*evening
    return delta, dict(wool=int(mask.sum()), animal_m=d, flank=float(tint[mask].mean()))


def hunters(t, detail=True):
    human = (t.tag>=7) & (t.tag<=9)
    spear = t.tag==10
    if not (human.any() or spear.any()):
        return np.zeros_like(t.bgr), {}
    k = t.night
    lamp = np.array(t.lamps['Actors • sunlight along the coat and shoulder'])
    r, b = t.bgr[..., 2], t.bgr[..., 0]
    skin = ease(9., 67., r-b)
    light = ease(34., 133., t.lum)
    bright = ease(148., 225., t.lum)
    amber = vec(.77, 1.04, 1.25)*(1.-k)+vec(1.35, 1.13, .84)*k
    diffuse = 1.-t.low*.43
    output = np.zeros_like(t.bgr)
    shutter, report = exposure(t)
    for tag, name in [(7, 'lead'), (8, 'thrower'), (9, 'rear'), (10, 'weapon')]:
        mask = t.tag==tag
        if not mask.any():
            continue
        exposed = shutter[:,:,tag-7,:] if shutter is not None else None
        body, edge, key, distance = envelope(t, mask, .82, lamp, exposed)
        # 受光側の肩と、直射の届かない革を別々に拾う。投げ手の腕を先に読む。
        if tag<10:
            power = 1.24 if tag==8 else .89
            beam = (light*9.4+skin*light*8.7+edge*8.1)*body
            sun = (beam+(5.4*key+9.1*edge))*(1.-bright*.86)
            grain = (t.grove*.16+t.micro*.095) if detail else 0.
            halo = (sun*power+grain*body)*diffuse
            shade = (body*(1.-light)*(1.-k*.45))[..., None]*vec(4.3, 1.6, .54)
            output += halo[..., None]*amber+shade
            output += (t.low*(body*light*8.+edge*20.))[..., None]*amber
        else:
            bounce = (body*light*9.4+10.7*key+7.3*edge)*(1.-bright)
            output += bounce[..., None]*amber
        report[name+'_m'] = distance
        report[name+'_px'] = int(mask.sum())
    return output*float(ease(927, 941, t.g)), report
