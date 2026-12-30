"""距離は光軸方向のm。屈折力と入射瞳径を補間し、被写体を送る。"""
from library8 import OUT, PULL, RETURN, load


def ease(f, a, b):
    t = min(1., max(0., (f-a)/(b-a)))
    return t**3 * (10+t*(-15+6*t))


def mix(a, b, w):
    return a+(b-a)*w


def read_depth():
    rows = load(OUT/'depth.json')
    assert [r['F'] for r in rows] == list(range(45,410))
    return {r['F']:r for r in rows}


def pull(depth, f):
    r = depth[f]
    opening = ease(f, 57., 83.)
    settle = ease(f, 337., 395.)
    portrait = .77*r['profile'][1]+.23*r['profile'][0]
    face = mix(portrait, r['chin_finger'][1], .26*(1.-ease(f,138.,165.)))
    # 紙を押さえる左手でなく、右人差し指から芯先の接点へ。動作の加速を先取りしない。
    grip = r['grip'][1]
    writing = mix(grip, r['lead'][2], .96*ease(f,211.,256.)*(1.-ease(f,309.,341.)))
    weight = ease(f,154.,215.)
    actor = mix(1./face, 1./writing, weight)
    diopter = mix(1./r['focus'], actor, ease(f,57.,76.)*(1.-ease(f,311.,341.)))
    # 引き始めは月の円を読み、横顔が入った後に開く。紙面へ移ってから徐々に絞る。
    pupil = 1./mix(2.15, 1.32, ease(f,72.,121.))
    pupil = mix(pupil, 1./1.61, ease(f,166.,239.))
    pupil = mix(pupil, 1./2.09, ease(f,280.,333.))
    aperture = mix(1./r['fstop'], pupil, opening*(1.-settle))
    px = r['lens']**2*1280./36000.*aperture
    circles = {name:[abs(1./z-diopter)*px for z in r[name]]
               for name in ('profile','grip','sleeve','chin_finger','sheet','bulb')}
    circles['infinity'] = diopter*px
    circles['lead'] = abs(1./r['lead'][2]-diopter)*px
    return dict(focus_m=1./diopter, fstop=1./aperture, coc_px=circles, original_m=r['focus'],
                original_fstop=r['fstop'], reach=weight, opening=opening, settle=settle)


def lamp_plan(f, name):
    if name == PULL:
        return {}, 0.
    assert name == RETURN
    # 腕が離れた時に紙から顔へ返る光が減り、机に落ちる影と芯が現れる。
    desk = ease(f,155.,234.)
    weight = ease(f,57.,83.)*(1.-ease(f,317.,366.))
    table = {
        'Leather return': (.36,.51), 'Ivory bounce': (.63,.42),
        'Green shade return': (.77,.86), 'Eye': (1.46,.92),
        'Temple': (1.51,1.32), 'Crown': (1.22,1.37),
        'Draft bounce': (1.,.62), 'Reading nook': (.52,.37),
        'Glancing pages': (.46,.38), 'Reflected moon': (1.59,1.84),
        'Lit vellum': (.65,.76), 'Print': (.52,.70),
    }
    return {n:mix(1.,mix(a,b,desk),weight) for n,(a,b) in table.items()}, weight*desk
