"""点火、燃焼、噴射を機体時計に合わせる。煙幕の流体とシャッター時計は別々に保存。"""
from math import cos, sin
from functools import partial
from mathutils import Quaternion,Vector
import numpy as np
import plume, spray, smoke05, effects05
import scud
from flight import key,curve
from camera_path import linear
from retime import curves
from transfer03 import array_hash
from base05 import sha, read
from ascent import ENGINE,RELEASE,FULL,END,DELTA,chamber,height,smooth
import boil, wake, reflux


def jet(i,f):
    start=ENGINE+6*((i+1)//2)
    flame=smooth(f,start,start+14.)
    mass=chamber(f)
    free=smooth(height(f),0.,52.)
    ring=sin(i*2.37+f*.341)+.74*sin(i*.73+f*.617)
    # 発射台で折れ曲がる炎から、拘束のない長い排気柱へ。
    length=1.67+flame*(5.31+6.92*mass+free*1.61+ring*(.611+.68*free))
    x,y=plume.PORTS[i]
    q=Quaternion(plume.UP,i*1.94+.254*sin(f*.21+i))
    r=1.92+.245*mass+free*.116+.066*ring
    return ((x,y,1.021-.5*length),q,(r,r,.5*length),smooth(f,start,start+7.4))


def steam(i,start,f):
    side=1. if i%2==0 else -1.
    t=(f-start)/30.
    seeds=(.9,.07,1.65,.26,.62,1.79,.04,1.28)
    seed=seeds[i]
    x=side*(1.91+8.39*t+seed*.615)
    h=.47+1.49*t+.48*sin(3.11*t+seed*.75)
    pos=Vector((x,8.36+1.12*t+.328*sin(3.67*t+seed),h))
    q=Quaternion(plume.UP,side*.41*sin(t*2.19+seed))@Quaternion((0.,1.,0.),side*(1.97*t+.47*seed))
    r=1.493+1.87*t
    weight=smooth(f,start,start+13)*(1.-smooth(f,start+30,start+65))
    return pos,q,(r*1.47,r*.94,r*.72),weight*(.17+.226*chamber(f))


def clock(shot):
    cells=shot.burn.cells
    steps=(154,171,208,224,288,320,376,401)
    counters=dict(fuel=0,runoff=0)
    # 書き換えるのは噴流と跳ね返りの移流だけ。冷却パージのキーは元のまま。
    for j,(o,first,last,fn,tint,name) in enumerate(cells.list):
        if name=='purge':
            cells.list[j]=(o,first-97,last-97,lambda f,old=fn:old(f+97),tint,name)
            continue
        i=counters[name]
        counters[name]+=1
        if name=='fuel':
            first,last=ENGINE+6*((i+1)//2),END
            fn=partial(jet,i)
        else:
            first=steps[i]
            last=first+65
            fn=partial(steam,i,first)
        o.animation_data_clear()
        sh=next(cells.shapes[k] for (keyname,k),v in cells.grids.items() if v==o.data and keyname==name)
        for f in range(first-2,last+3):
            pos,q,r,_=fn(f)
            key(o,f,location=pos,rotation_quaternion=q,scale=tuple(2*max(.01,u)/v for u,v in zip(r,sh)))
        linear(o)
        cells.list[j]=(o,first,last,fn,tint,name)
    assert counters==dict(fuel=5,runoff=8)
    shot.ash.offset-=DELTA
    for o in [shot.ash.sheet,*shot.ash.coal.layers,shot.ash.coal.far]:
        if not o.animation_data or not o.animation_data.action:continue
        action=o.animation_data.action
        for fc in curves(action):
            for p in fc.keyframe_points:
                assert p.interpolation=='LINEAR'
                p.co.x+=DELTA
            fc.update()
        action.update_tag()
    # 粒子シャッターの形状キーはVeil.offsetから実フレームを復元する。
    manifest=read(boil.OUT/'simulation.json')
    assert len(manifest['frames'])==400 and boil.hashlib.sha256(boil.source().encode()).hexdigest()==manifest['source']
    shot.trench={r['frame']:r['sha256']for r in manifest['frames']}
    shot.wake=wake.Wake(shot)
    shot.reflux=reflux.Bank(shot)
    scud.cooling(shot)


def vapor(shot,f):
    q=shot.burn.water
    if f<ENGINE:return q.update(f+97)
    n=f+86
    o=q.field
    o.hide_render=o.hide_viewport=n>=630
    if o.hide_render:return {}
    src=boil.volume(n)
    assert sha(src)==shot.trench[n]
    o.data.filepath=str(src)
    o.data.grids.load()
    assert {'density','mist','fire','velocity'}.issubset({g.name for g in o.data.grids})
    q.wave.default_value=(n-162)/30.
    q.gain.default_value=(.553+.319*smooth(f,143,162)+1.66*chamber(f))*(1.-smooth(f,460,544))
    return dict(frame=n,gain=q.gain.default_value,sha256=shot.trench[n])


def development(shot,f):
    if f<=243:return smoke05.film(shot,f)
    if f>=DELTA+244:return smoke05.film(shot,f-DELTA)
    # 煙幕に切り替わるまで新規の乱数番地と同じレンズ周辺減光を使う。
    w,h=shot.sc.render.resolution_x,shot.sc.render.resolution_y
    y,x=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    z=np.random.default_rng(10000+f).normal(0.,1.,(h,w))
    rgba=np.ones((h,w,4),'f')
    rgba[:,:,:3]=(1.-.032*(x*x+.78*y*y)**2+.016*z)[:,:,None]
    image=next(t.image for t in shot.exposure.tree.nodes if t.type=='IMAGE'and t.image and t.image.name.startswith('Lens response'))
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    shot.bridge.glare.inputs['Strength'].default_value=.14
    return dict(clock=10000+f,sigma=.016,mix=0.,hash=array_hash(rgba),glare=.14)


def site(shot,f,group='frames'):
    gain=curve(f,16,32)
    n=f+97
    tail=n-DELTA
    burn=shot.burn
    scale=effects05.pr.scale(636+f)
    for o in shot.additional:
        if o.hide_render!=o.hide_viewport:o.hide_render=o.hide_viewport
    hot=(.191*smooth(f,ENGINE,ENGINE+21)+.809*chamber(f))*(1.-curve(tail,338,14))
    for i,o in enumerate(burn.fires):
        start=ENGINE+6*((i+1)//2)
        spark=smooth(f,start,start+4)*(1.-smooth(f,start+6,start+18))
        o.data.energy=(hot*4120.*smooth(f,start,start+7)+spark*2530.)*(1.+.079*cos(.82*f+i))
    back=hot*(1.-smooth(height(f),2,37))
    burn.trench.data.energy=11300*back
    for i,o in enumerate(burn.kickers):
        splash=smooth(f,239,308)*(1.-smooth(f,392,445))
        o.data.energy=5200*back*(1.+.094*sin(i+f*.841))*(1.+splash*(.29+.265*cos(2.61*i)))
    for o in burn.spill:o.data.energy=3310.*curve(n,53,109)*(1.-smooth(f,234,435))
    for o in burn.fill:o.data.energy=715.*curve(n,171.,47.)*(1.-smooth(f,347,441))
    for o,r in shot.radius.items():
        o.data.energy*=scale*scale*gain
        o.data.shadow_soft_size=r*scale
    shot.indirect.data.energy=sum(o.data.energy for o in burn.fires)*.69*smooth(height(f),3.,16.)
    shot.indirect.data.shadow_soft_size=5.8*scale
    for i,lamp in enumerate(shot.crossfeed):
        lamp.data.shadow_soft_size=scale*2.02
        lamp.data.energy=shot.indirect.data.energy*(.237+.017*cos(.776*f+i*1.658))
    state=burn.cells.update(f,dict(fuel=(hot,4.23+.38*smooth(height(f),23.,41.)),purge=(1.181*gain,0.),runoff=(.861,0.)))
    for m,rate,radiance,clock_node in burn.cells.shaders.values():
        if clock_node:clock_node.default_value=n/30.
    k=n if n<=240 else 240.+12.*smooth(f,143,235)+54.*smooth(f,215,490)+54.*smooth(f,686,744)
    state.update(thrust=chamber(f),radiance=hot,quench=vapor(shot,f),pressure=float(spray.wet(n)),
                 particles=shot.wake.steam(f),detail=shot.detail.update(k),start=gain,wake=shot.wake.update(f))
    if f<48:
        fading=curve(f,26,22)
        for b in shot.detail.taper:b.width*=fading
        for pinch,melt in shot.detail.skins:pinch.default_value*=fading
        shot.detail.proximity.default_value*=curve(f,16,31)
    if f<30:
        for o in shot.detail.detail:o.hide_render=o.hide_viewport=True
        state['detail']=0
    state['day']=shot.eclipse.dusk(tail,False)
    shot.sc.frame_set(f)
    shot.dawn.update()
    state['front']=reflux.front(shot,f,group)
    state['return']=shot.reflux.update(f,group!='clear')
    shot.wake.emit.default_value=0. if group=='cold' else 1.
    shot.wake.absorb.default_value=0. if group=='thin' else 1.
    state['film']=development(shot,f)
    shot.dawn.update()
    if 47<=f<=49:state['attachment']=shot.cape.verify_latched(shot.dawn.depsgraph)
    if f>=31:state['joint_mm']=shot.cape.gaps(shot.dawn.depsgraph)['maximum_gap_mm']
    state['height']=shot.cape.hero.matrix_basis.translation.z
    assert abs(state['height']-height(f))<.00003,(state['height'],height(f))
    state['surface_count']=sum(not o.hide_render for o in shot.cape.surface)
    state['flow']={o.name:array_hash(np.array(o.matrix_world))for o in shot.eclipse.upper if not o.hide_render}
    return state
