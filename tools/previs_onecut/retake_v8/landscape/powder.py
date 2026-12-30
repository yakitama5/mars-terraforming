"""風で運ばれる穂の細かな屑と、確認済みの足跡からだけ上がる土煙。"""
import ctypes as ct
from functools import lru_cache

import cv2 as cv
import numpy as np

from plain import blur, ease, project, speed, vec
import plates as p

W, H = p.W, p.H
FP = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
TAKE = p.V7/'basin/Tension02'


@lru_cache(maxsize=1)
def engines():
    lib = p.library('powder.cpp', p.BASE/'retake_v7/skies/troposphere.cpp')
    integer = ct.c_int
    return (p.function(lib, 'lift', integer, integer, FP, integer, FP, FP, FP),
            p.function(lib, 'drift', integer, integer, integer, FP, FP, FP))


@lru_cache(maxsize=1)
def impacts():
    earlier = p.read(p.V4/'scene02/motion01/dust.json')
    rail = p.read(p.V4/'scene03/motion01/dust.json')
    assert rail['previous'] == earlier
    # 最至近の足はV7が測った足底で補正。旧土煙との差は4cm弱。
    contact = next(r for r in p.read(TAKE/'foot.json')['rows'] if r['frame']==541)
    assert abs(contact['gap_mm'])<.1
    events = []
    for n, (who, f, point, heading) in enumerate(earlier+rail['extra']):
        if f < 541.:
            continue
        if who==0 and f==541.:
            assert np.linalg.norm(np.array(point)-contact['center']) < .041
            point = contact['center']
        main = who==0
        rng = np.random.default_rng(7403+n*257)
        count = 62 if main else 24
        scale = .27 if main else .08
        phi = rng.uniform(-np.pi, np.pi, count)
        side = np.array([heading[1], -heading[0], 0.])
        along = np.array(heading)
        rays = np.cos(phi)[:, None]*side + np.sin(phi)[:, None]*along
        start = point + rays*rng.uniform(.62, 1.15, (count, 1))*scale
        velocity = rays*rng.uniform(.37, 1.31, (count, 1))-along*(.29 if main else .68)
        velocity[:, 2] = rng.uniform(1.15, 3.06 if main else 2.17, count)
        size = rng.uniform(.0006, .0059 if main else .0036, count)
        power = rng.uniform(35., 137., count)
        events.append(dict(frame=f, point=np.array(point), along=along, side=side,
                           main=main, phase=float(rng.uniform(1., 134.)), start=start,
                           velocity=velocity, size=size, energy=power, source=n))
    assert min(event['frame'] for event in events) == 541.
    return events


@lru_cache(maxsize=1)
def bristle():
    # 根の近くの微細な糠。横風が先行し、各振動を受けた後でだけ細かな屑が舞う。
    origin = np.array(p.read(TAKE/'stalk.json')['position'])
    record = p.read(TAKE/'steps.json')
    clocks = np.array(record['frames']) + 360
    strength = np.array(record['amplitude_mm'])
    assert list(clocks)==[757, 797, 830, 858, 882, 901]
    rng = np.random.default_rng(643317)
    cnt = 202
    start = rng.uniform(674., 897., cnt)
    local = rng.uniform([-.77, -.53, .11], [.79, 1., .77], (cnt,3))
    lifetime = rng.uniform(.94, 3.5, cnt)
    bright = rng.uniform(37., 98., cnt)
    size = rng.uniform(.00033, .00126, cnt)
    # 反応の強さ、場所・長さは立ち上がり毎にばらつく。
    for g, a in zip(clocks, strength):
        extra = int(5+a*1.8)
        start = np.r_[start, g+rng.uniform(0., 2.6, extra)]
        local = np.vstack((local,rng.uniform([-.51, -.17, .13], [.54, .41, .48], (extra,3))))
        lifetime = np.r_[lifetime, rng.uniform(.29, 1.11, extra)]
        bright = np.r_[bright, rng.uniform(51., 133., extra)]
        size = np.r_[size, rng.uniform(.0004, .00151, extra)]
    phase = rng.uniform(-np.pi, np.pi, len(start))
    velocity = rng.normal([-.175, .056, .004], [.046, .045, .023], (len(start),3))
    return start, lifetime, phase, velocity, local+origin, bright, size


def pollen(t):
    g = t.g
    start, life, phase, motion, seeds, bright, size = bristle()
    age = (g-start)/30.
    live = (age>0.) & (age<life)
    dt, phi = age[live], phase[live]
    spin = dt*4.3+phi
    gust = np.exp(-3.8*dt)
    kick = np.where(life[live]<1.17, .13, .028)
    wind = motion[live]
    position = seeds[live] + wind*dt[:, None]
    velocity = wind.copy()
    position[:, 0] += .013*np.sin(spin) + .004*np.cos(2.5*spin+phi)
    position[:, 2] += .017*np.sin(spin*.72-phi)+kick*(1.-gust)-.031*dt
    velocity[:, 0] += .056*np.cos(spin)-.043*np.sin(2.5*spin+phi)
    velocity[:, 2] += .053*np.cos(spin*.72-phi)+3.8*kick*gust-.031
    fraction = dt/life[live]
    amount = bright[live]*ease(0., .24, fraction)*ease(1., .52, fraction)
    amount *= .66+.34*np.sin(spin*.94+phi)**2
    amount *= ease(735, 761, g)*(1.-ease(891, 910, g))
    return position, velocity, 1.46*size[live], amount*1.60


def grit(events, stage):
    particles = []
    for event in events:
        dt = (stage-event['frame'])/30.
        if not 0.<dt<.68:
            continue
        point = event['point']
        v = event['velocity']
        pos = event['start'] + v*dt
        pos[:, 2] -= .5*9.81*dt*dt
        live = pos[:, 2]>point[2]
        if not live.any():
            continue
        current = v[live].copy()
        current[:, 2] -= 9.81*dt
        amount = event['energy'][live]*ease(0., .049, pos[live,2]-point[2])
        particles.append((pos[live],current,event['size'][live],amount))
    return tuple(np.concatenate(part) for part in zip(*particles)) if particles else None


def shape(t, particles, target, depth):
    pos, vel, radius, energy = particles
    x, y, d = project(pos, t.g)
    keep = (d>.13) & (x>-128.) & (x<W+128.) & (y>-128.) & (y<H+128.)
    if not keep.any():
        return 0
    pos, vel = pos[keep], vel[keep]
    x, y, d = x[keep], y[keep], d[keep]
    # 半コマの露光。舞台時計で動く塵と、カメラの引きの両方をサンプル。
    prev = p.read(p.record(t.g-1))['camera']
    nxt = p.read(p.record(t.g+1))['camera']
    lo = prev.get('stage', prev['frame'])
    hi = nxt.get('stage', nxt['frame'])
    x0, y0, _ = project(pos-vel*((t.stage-lo)/30.), t.g-1)
    x1, y1, _ = project(pos+vel*((hi-t.stage)/30.), t.g+1)
    dx, dy = np.clip((x1-x0)*.25, -156., 156.), np.clip((y1-y0)*.25, -156., 156.)
    iris = np.minimum(11., t.coc(d)*.25)
    a = np.minimum(radius[keep]*t.focal/d, 4.)
    sigma = np.sqrt(.48**2+(.62*a)**2+iris**2)
    amount = energy[keep]*np.minimum(1., .56*a*a/sigma**2)
    data = np.stack([x, y, d, dx, dy, sigma, amount], axis=1).astype('f')
    engines()[1](W, H, len(data), data, depth, target)
    return int(keep.sum())


@lru_cache(maxsize=256)
def slope(source):
    # 旧舞台の地表の勾配。斜面上の着地点が各後流の原点になる。
    from sweep import heights
    e = next(e for e in impacts() if e['source']==source)
    x,y = -e['along'],e['side']
    points = e['point']+.08*np.stack([x,-x,y,-y])
    a,b,c,d = heights(points)
    return (a-b)/.16,(c-d)/.16


def clouds(t, events):
    groups = []
    active = []
    distances = []
    for event in events:
        dt = (t.stage-event['frame'])/30.
        heavy = event['main']
        life = .88 if heavy else .59
        if not 0. < dt < life:
            continue
        power = ease(0., .076, dt)*ease(life, .168, dt)
        phi = event['phase']
        point = event['point']
        size = 1. if heavy else .48
        along, side = event['along'], event['side']
        dx,dy = slope(event['source'])
        # 沈む足の前を空け、足裏の両側から後方へ流れる細砂。風に浮いた上端も0.6m未満。
        expand = 1.-np.exp(-6.1*dt)
        back = .36+2.23*dt
        half = .31+.19*expand+.161*dt
        height = (.093+.233*expand+.071*dt)*(1.54 if heavy else 1.27)
        bounds = np.array([[u,v,h+dx*u+dy*v] for u in (-.31,back) for v in (-half,half)
                           for h in (0.,height)])*size
        corners = point+bounds@np.stack([-along,side,[0.,0.,1.]])
        u,v,z = project(corners,t.g)
        if max(z)<.075:
            continue
        box = [0.,0.,W,H] if min(z)<=.075 else [min(u),min(v),max(u),max(v)]
        if box[2]<0 or box[3]<0 or box[0]>=W or box[1]>=H:
            continue
        amount = power*(2.18 if heavy else 2.43)*(1.+.19*np.cos(phi))
        amount *= .64+.36*ease(.56,3.3,np.mean(z))
        groups.append([*point,*along[:2],dx,dy,size,dt,amount,phi,back,half,height,*box])
        active.append(event['source'])
        distances.append(max(.38,float(np.mean(z))))
    out = np.zeros((H,W,2), 'f')
    if groups:
        pieces = np.array(groups, 'f')
        assert pieces.shape[1]==18
        depth = getattr(t,'ground_depth',t.d)
        engines()[0](W, H, p.rays(t.eye,t.rot,t.focal,W), len(pieces), pieces, depth, out)
        # 毛と草の先で生じる凹凸を、露光と合焦距離に合わせて馴染ませる。
        d = float(np.median(distances))
        v = speed(t.g,d)
        iris = float(np.clip(.25*t.coc(d),0.,3.))
        sx, sy = np.clip(np.hypot(.108*v, .63+iris), .73, 9.4)
        out = blur(out, sx, sy)
    return out, sorted(active)


def contact(t,events):
    # 面から12cm以内へ降りた足先だけを受け、露光時に見える土と低い草の直下を締める。
    eye,forward,right,down = p.rays(t.eye,t.rot,t.focal,W).reshape(4,3)
    depth = getattr(t,'ground_depth',t.d)
    sun = vec(*t.lamps['Savanna • warm sunlight'])
    shade = np.zeros((H,W),'f')
    visible = []
    for e in events:
        age = t.stage-e['frame']
        if not e['main'] or not 0.<age<15.:
            continue
        center = e['point'].astype('f')
        x,y,d = project(center,t.g)
        if d<=.18 or not (-.18*W<x<1.18*W and -.1*H<y<1.16*H):
            continue
        radius = t.focal*1.25/max(.2,d-1.25)
        l,r = max(0,int(x-radius)),min(W,int(x+radius+1))
        a,b = max(0,int(y-radius)),min(H,int(y+radius+1))
        if l>=r or a>=b:
            continue
        part = np.s_[a:b,l:r]
        tag = t.tag[part]
        i,j = np.nonzero(tag==6)
        if not i.size:
            continue
        sx,sy = slope(e['source'])
        def local(i,j,z):
            direction = forward+(l+j[:,None]).astype('f')*right+(a+i[:,None]).astype('f')*down
            q = (eye-center)+direction*z[part][i,j,None]
            h = q[:,2]+q@e['along']*sx-q@e['side']*sy
            return q[:,:2],h
        foot,h = local(i,j,t.d)
        close = (h<.12)&(np.sum(foot*foot,axis=1)<.65**2)
        if not close.any():
            continue
        size = close.sum()*(d/t.focal)**2
        point = np.mean(foot[close],axis=0)*.56
        support = ease(.001,.039,size)*ease(.12,.006,float(h[close].min()))
        pulse = ease(0.,1.92,age)*ease(15.,9.,age)*support
        i,j = np.nonzero((tag==1)|(tag==5))
        if not i.size:
            continue
        soil,h = local(i,j,depth)
        offset = soil-point+sun[:2]*.054
        dist2 = (offset@e['along'][:2]/.7)**2+(offset@e['side'][:2]/.53)**2
        shade[a+i,l+j] += np.exp(-dist2*1.5)*ease(.36,.033,h)*pulse
        visible.append(float(d))
    if visible:
        rx,ry = t.sigma(float(np.median(visible)),1.32)
        shade = blur(shade,rx,ry)
    return np.minimum(shade,1.)


def grade(t, room=1.):
    g = t.g
    pts = np.zeros((H,W), 'f')
    out = np.zeros_like(t.bgr)
    report = {}
    if 735 < g < 910:
        report['chaff'] = shape(t, pollen(t), pts, t.d)
    clear = ease(228., 125., t.lum)
    out += (np.minimum(pts,101.)*clear)[...,None]*vec(.71, .94, 1.12)
    if g > 901:
        events = [e for e in impacts() if 0. < t.stage-e['frame'] < 50.]
        shots = grit(events,t.stage)
        sunset = float(ease(1084.,1114.,g))
        if shots:
            pts.fill(0.)
            report['sand'] = shape(t, shots, pts, getattr(t,'ground_depth',t.d))
            energy = np.minimum(pts,85.)*clear*(.58-.44*sunset)
            out += energy[...,None]*vec(.64,.92,1.09)
        field, active = clouds(t,events)
        density, light = cv.split(field)
        # 地面は足に遮られて暖かい反射光だけが残り、凹凸の上端に空の色を受ける。
        # 厚い部分には奥からの光が届きにくい。重なった後流の中央が発光しないようにする。
        direct = light[...,None]/np.maximum(.003,density[...,None])/(1.+.58*density[...,None])
        sunlight = blur(t.layers()[0],4.15)
        day = vec(57.,85.,116.)+direct*vec(67.,81.,91.)
        day *= (.924+.196*sunlight)[...,None]
        dusk = vec(26.,41.,67.)+direct*vec(25.,34.,47.)
        air = day*(1.-sunset)+dusk*sunset
        strength = room*(.96+.51*ease(928.,975.,g))*(1.-.69*ease(1100.,1146.,g))
        # 細い流れの間に見える草と足先を残す。薄い縁での増光は密度に比例。
        cover = .58
        opacity = cover*(1.-np.exp(-density*float(strength)/cover))
        shade = contact(t,events)
        out -= ((.37-.091*sunset)*shade*(1.-opacity))[...,None]*t.bgr*vec(.84,.96,1.)
        out += opacity[...,None]*(air-t.bgr)
        report.update(strikes=active,density=float(np.max(density)),opacity=float(np.max(opacity)),
                      pressure=int(np.sum(shade>.03)),dust_px=int(np.sum(opacity>.025)))
    return out*float(1.-ease(1141,1168,g)), report
