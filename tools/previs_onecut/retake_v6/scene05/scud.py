"""傾いた散水の筋と、低い位置で反射した飛沫。接触点の不均一さを滞空時間中も保つ。"""
import numpy as np

def pulse(x):
    t=np.clip(x,0.,1.)
    return t*t*t*(10.+t*(-15.+6.*t))

def pattern(points,velocity,t,frame):
    x,y=points.T[:2]
    theta=np.arctan2(y,x)
    r=np.hypot(x,y)
    born=frame/30.-t
    wind=.174*np.sin(1.42*born)+.332*np.sin(.75*born+.815)
    lip=np.sin(theta*3.19+wind+.42*np.cos(4.9*theta-.267*r))+.44*np.sin(.571*r+8.*theta-1.01*born)
    shelf=np.cos(theta*11.+.863*born+1.452*r)+.52*np.cos(.45*born-.655*theta)
    flow=.586*lip+.428*shelf+.211*np.sin(2.397*born-1.4*y)
    exposure=.067+.933*pulse((flow+.65)/.992)
    pulse_in=pulse((born-7.94)/1.47)
    envelope=pulse((frame-220.)/65.)
    strength=1.-envelope*(1.-exposure)
    turn=.57*lip-.23+.21*np.sin(theta-2.14)
    v=velocity.copy()
    shift=pulse_in*(1.57+1.37*turn)
    v[:,0]+=shift*np.cos(theta)-pulse_in*(.681*np.sin(theta)+.38)
    v[:,1]+=shift*np.sin(theta)+pulse_in*(.862*np.cos(theta)-1.126)
    v[:,2]*=1.+pulse_in*(.377*turn-.14)
    # 発射時刻で初速を決め、露光中には再抽選しない。
    return v,strength

def ballistic(spray,t,frame,velocity):
    # 着水時に砕ける水塊。水のシートが裂けた先端と細い滴を別の初速で射出する。
    # 乱れは離水時刻と着水位置で決め、一つの弾道の途中で切り替えない。
    x,y=spray.p[:,:2].T
    birth=frame/30.-t
    r=np.hypot(x,y)
    a=spray.port*1.426
    wave=np.sin(.483*x+.871*y+3.91*birth+a)+.477*np.cos(2.04*x-.381*y+5.2*birth)
    roots=np.cos(1.94*y-1.2*x+.77*birth-1.443*np.sin(.38*r-1.21*birth))
    coherent=pulse(.41+.31*wave+.45*roots)
    fraction=np.sqrt(.107/np.maximum(.064,spray.capture))
    mass=(.216+.68*coherent+.132*spray.cohesion)*(1.+.61*pulse((12.5-r)/3.67))
    carry=velocity.copy()
    carry[:,2]*=(.766+.52*coherent)*(1.72-.887*spray.cohesion)
    turn=(roots+.51*wave)*.618
    carry[:,0]-=y*turn/r
    carry[:,1]+=x*turn/r
    return carry,np.clip(fraction*mass,.076,1.17)

def cooling(shot):
    from materials import Shader
    layer=shot.eclipse.ash.sheet
    mat=layer.data.materials[0]
    s=Shader(mat.node_tree)
    vol=next(n for n in s.tree.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
    def source(name):
        return vol.inputs[name].links[0].from_socket
    d=source('Density')
    color=source('Color')
    warm=source('Emission Color')
    fire=source('Emission Strength')
    mix=shot.cooling=s.value('Steam mixed with wet soot',0.)
    steam=s.node('Attribute',attribute_name='mist').outputs['Fac']
    ash=s.node('Attribute',attribute_name='density').outputs['Fac']
    p=s.node('TexCoord',object=shot.eclipse.ash.root).outputs['Object']
    stamp=shot.eclipse.ash.clock
    coord=s.plus(p,s.scale((.314,-.63,.29),stamp))
    churning=s.noise(coord,1.38,3,.571,.161)
    irregular=s.range(churning,.296,.724,.42,1.16)
    optical=s.mul(shot.eclipse.ash.weight,s.mul(irregular,s.add(s.mul(.51,ash),s.mul(.41,steam))))
    den=s.add(s.mul(d,s.add(1.,s.mul(-.773,mix))),s.mul(.773,s.mul(optical,mix)))
    # 高温の渦が入る前に水滴が散乱する冷光。自発光との和を取った後に色を正規化。
    halo=s.mul(den,s.mul(mix,s.range(churning,.36,.696,.211,.097)))
    total=s.add(fire,halo)
    ratio=s.calc('DIVIDE',halo,s.add(total,.0000001))
    c=s.plus(warm,s.scale(s.vec('SUBTRACT',(.891,.898,.923),warm),ratio))
    tint=s.plus(color,s.scale(s.vec('SUBTRACT',(.698,.718,.737),color),s.mul(mix,.563)))
    s.set(vol,Color=tint,Density=den,Emission_Color=c,Emission_Strength=total)
    shot.base_step=layer.data.render.step_size
