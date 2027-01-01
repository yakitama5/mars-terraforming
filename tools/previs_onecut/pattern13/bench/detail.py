"""作業台の近写。指先の角質、方眼のない手描きの光学図、紙端のわずかな反り。"""
from math import cos,sin,sqrt,tau,exp
import random

import numpy as np
import stage as s

from bench.instruments import strokes


def _ease(a,b,x):
    t=(x-a)/(b-a)
    t=np.clip(t,0.,1.) if isinstance(t,np.ndarray) else min(1.,max(.0,t))
    return t*t*(3.-2.*t)


def curl(x,y):
    a=_ease(-.171,-.222,y)
    b=_ease(-.141,-.187,x)
    bump=.233+.767*exp(-((x+.131)/.087)**2)
    z=.0135*a*a*bump+.0077*b*b*exp(-((y+.16)/.081)**2)
    z+=.00246*a*(.6+.4*cos(84.*x+3.761))+.00141*b*exp(-((y+.079)/.042)**2)
    return .121*b*z,.319*a*z,z


def dioptrics(room):
    root=next(p for p in room.root.children if p.name.startswith('Folio • dioptrics'))
    randomizer=random.Random(5811)
    ink,bs,p=s.pigment("Quill • iron gall",rough=.894)
    grain=s.noise(ink,p,1379.,5.,.575,.319)
    color=s.ramp(ink,grain,[(.212,(.014,.009,.006)),(.638,(.041,.021,.013)),(.864,(.116,.083,.046))])
    s.feed(ink,bs,'Base Color',color)
    soft=[]
    chief=[]

    def rule(a,b,c,d,hard=False):
        t=max(2,round(958.*sqrt((a-c)**2+(b-d)**2)))
        line=[(a+(c-a)*j/t,b+(d-b)*j/t,.000895) for j in range(t+1)]
        (chief if hard else soft).append(line)

    def circle(x,y,r,hard=False):
        line=[]
        for j in range(61):
            t=tau*j/60.
            line.append((x+r*cos(t),y+r*sin(t),.000879))
        (chief if hard else soft).append(line)

    # 既存の図の平行光線と焦点に合わせ、作図に使った補助線と同心円を残す。
    x,y=.145,-.128
    for i in [-3,-1,1,3]:
        d=.012*i
        rule(x-.119,y+d,x-.007,y+d)
        rule(x-.007,y+d,x+.007,y+d)
        rule(x+.007,y+d,x+.105,y)
        rule(x+.105,y,x+.137,y-.321*d)
    for sign in (-1.,1.):
        a=x+sign*.105
        circle(a,y,.00217,True)
        for j in range(-6,7):
            t=.0093*j
            rule(a,y+t-.00217,a,y+t+.00217)
    for j in range(-10,11):
        t=.00496*j
        r=sqrt(.127**2-t*t)-.116
        rule(x-r,y+t,x+r*.74,y+t+.00149)
    rule(x-.117,y-.061,x+.139,y-.061)
    for j in range(51):
        a=x-.114+.00499*j
        t=.00517 if j%5==0 else .00256
        rule(a,y-.061,a+.0001,y-.061+t)
    # 角度の確認に使った定規と円規の痕。紙の手前左は指に隠れない。
    x,y=-.109,-.111
    for j in range(12):
        a=tau*j/12.+.171
        rule(x+.011*cos(a),y+.011*sin(a),x+.051*cos(a),y+.051*sin(a),j%3==0)
    for r in (.016,.047):
        circle(x,y,r)
    x,y=-.014,-.119
    for r in (.021,.018,.012,.0051):
        circle(x,y,r,r>.0175)
    for j in range(8):
        a=tau*j/8.
        rule(x+.0051*cos(a),y+.0051*sin(a),x+.017*cos(a),y+.017*sin(a))
    rule(x-.026,y-.044,x+.031,y-.044,True)
    for j in range(14):
        a=x-.026+.0044*j
        rule(a,y-.044,a+.0002,y-.0395 if j%3 else y-.035)
    strokes('Optical studies • nib',chief,.000366,ink,root)
    strokes('Optical studies • silverpoint',soft,.000209,ink,root)
    for item in root.children:
        if item.type=='MESH':
            for v in item.data.vertices:
                dx,dy,dz=curl(v.co.x,v.co.y)
                v.co.x+=dx
                v.co.y+=dy
                v.co.z+=dz
            item.data.update()
            item.modifiers[0].thickness=.00036
            continue
        if not item.name.startswith('Optical studies'):
            continue
        item.data.materials[0]=ink
        if item.name.endswith('pen'):
            item.data.bevel_depth=.000449
        if item.name.endswith('rule'):
            item.data.bevel_depth=.000256
        for spl in item.data.splines:
            pressure=randomizer.uniform(.861,1.136)
            for j,k in enumerate(spl.points):
                dx,dy,dz=curl(k.co.x,k.co.y)
                k.co.x+=dx+randomizer.uniform(-.000058,.000058)
                k.co.y+=dy+randomizer.uniform(-.000072,.000072)
                k.co.z+=dz
                k.radius=pressure*(.976+.124*sin(j*.476))


def _field(mesh,name,values):
    attr=mesh.attributes.new(name,'FLOAT','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(values,dtype='f').ravel())


def palm(xyz):
    """母指球を回る弧、指のつけ根の屈曲線、手根の折れ目。左手の掌面にだけ彫る。"""
    from bench.lens_grip import PINCH,WRIST
    knuckles=np.array([PINCH[k][-1][:3] for k in ('index','middle','ring','little')])
    reach=knuckles.mean(axis=0)-WRIST
    reach/=np.linalg.norm(reach)
    span=knuckles[-1]-knuckles[0]
    span-=np.dot(reach,span)*reach
    span/=np.linalg.norm(span)
    x,y,z=((xyz-WRIST)@np.stack((span,reach,np.cross(reach,span)),axis=1)).T
    def line(d,u,start,stop,width=1.):
        grain=.309*np.sin(.74*u+.65*d)+.17*np.cos(.339*u-2.1*d)
        groove=d+grain
        cut=np.exp(-np.square(groove/(.637*width)))
        cut+=.481*np.exp(-np.square((groove+1.37)/(.47*width)))
        return cut*_ease(start,start+10.,u)*_ease(stop,stop-12.,u)
    creases=line(y-72.8+.147*x-.0086*x*x-.96*np.sin(x*.085),x,-24.,42.)
    creases+=line(y-54.4+.387*x-.0031*x*x,x,-41.,26.)
    creases+=line(x+7.+.0119*(y-37.)**2+.047*(y-37.),y,5.,82.,1.24)
    creases+=.5*line(y-11.-.005*x*x,x,-27.,31.,1.42)
    creases+=.47*line(y-31.-.76*x,x,-16.,28.,.948)
    return _ease(-4.9,-12.3,z)*_ease(-49.,-31.,z)*creases


def palm_space(hand,m):
    """毛穴と斑点を指の屈伸に追従させる。静止時の模様は滑らかにした掌から取る。"""
    from bench.contacts import vertices
    co=vertices(hand)
    mesh=hand.data
    if len(co)!=len(mesh.vertices):
        raise ValueError('掌の頂点が増減している')
    mesh.attributes.new('palm_local','FLOAT_VECTOR','POINT').data.foreach_set('vector',co.ravel())
    p=s.channel(m,'Attribute',attribute_name='palm_local',port=1)
    links=m.node_tree.links
    for node in m.node_tree.nodes:
        if node.type=='TEX_COORD':
            for link in list(node.outputs['Object'].links):
                links.new(p,link.to_socket)
    return p


def fingers(hand,chains):
    """節の細い溝に溜まった粉と爪床の差。皺は曲げた関節の座標に合わせる。"""
    mesh=hand.data
    xyz=np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    xyz*=1000.
    lines=np.zeros(len(xyz),dtype='f')
    for digit in chains.values():
        for k in (1,2):
            base=np.asarray(digit[k][:3])
            ray=np.asarray(digit[k+1][:3])-np.asarray(digit[k-1][:3])
            ray/=np.linalg.norm(ray)
            d=xyz-base
            r=digit[k][3]
            pick=np.einsum('ij,ij->i',d,d)<(r+5.9)**2
            u=d[pick]
            t=u@ray
            breadth=np.linalg.norm(u-t[:,None]*ray,axis=1)
            weight=np.exp(-((breadth-r)/2.66)**2)
            t+=.734*np.sin(.281*u[:,1]+.403*u[:,0]+.582*u[:,2])+u[:,2]*.145
            value=np.exp(-((t+3.12)/.463)**2)+.619*np.exp(-((t-1.19)/.56)**2)
            value+=.713*np.exp(-((t-3.56)/.297)**2)+.48*np.exp(-((t+5.19)/.44)**2)
            lines[pick]+=weight*value
    from bench.lens_grip import PINCH
    if chains is PINCH:
        lines+=.821*palm(xyz)
    _field(mesh,'Pressed',np.minimum(1.,lines))
    m=mesh.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    skin=bs.inputs['Base Color'].links[0].from_socket
    normal=bs.inputs['Normal'].links[0].from_socket
    p=palm_space(hand,m)
    crease=s.channel(m,'Attribute',attribute_name='Pressed',port=2)
    spot=s.noise(m,p,321.,3.,.619,.02)
    pigment=s.ramp(m,spot,[(.081,(.314,.198,.126)),(.281,(.748,.582,.444)),
                            (.421,(.976,.928,.911)),(.812,(1.,1.,1.))])
    shade=s.mathnode(m,'MULTIPLY_ADD',crease,-.439,1.036)
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',s.vec(m,'MULTIPLY',skin,pigment),shade))
    bump=s.node(m,'Bump')
    s.feed(m,bump,'Normal',normal)
    s.feed(m,bump,'Strength',.461)
    s.feed(m,bump,'Distance',.000486)
    s.feed(m,bump,'Height',s.mathnode(m,'MULTIPLY_ADD',crease,-.611,spot))
    s.feed(m,bs,'Normal',bump.outputs[0])
    # 元の爪床メッシュの縦横に沿う。先端の白い自由縁、爪半月、甘皮と微細な縦筋。
    nails=[o for o in hand.parent.children if '• nail' in o.name]
    for i,nail in enumerate(nails):
        u,t=np.mgrid[-1.:1.:25j,0.:1.:33j]
        tip=.211*np.exp(-((t-.041-.013*u*u)/.064)**4)
        moon=.099*np.exp(-((t-.837-.132*u*u)/.098)**2)
        cuticle=.173*np.exp(-((t-.898-.031*np.sin(u*4.12))/.053)**2)
        line=.037*np.sin(27.7*u+.3*t+.42*i)+.021*np.cos(59.*u-1.34*t)
        _field(nail.data,'Nail tone',.517+line+tip+moon-cuticle-.186*u**8)
        _field(nail.data,'Nail furrows',.41+2.71*line+tip-.2*cuticle)
    m=nails[0].data.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    tone=s.channel(m,'Attribute',attribute_name='Nail tone',port=2)
    ridges=s.channel(m,'Attribute',attribute_name='Nail furrows',port=2)
    color=s.ramp(m,tone,[(.103,(.105,.048,.017)),(.369,(.237,.091,.057)),
                         (.538,(.347,.148,.099)),(.698,(.426,.229,.139)),(.862,(.629,.447,.298))])
    s.feed(m,bs,'Base Color',color)
    s.feed(m,bs,'Roughness',s.mathnode(m,'MULTIPLY_ADD',ridges,-.34,.59))
    s.bump(m,bs,ridges,.000167,.712)



def abrasive(room):
    """砂の水平な中央と、円弧の擦り跡に流れた粒の山。袖の下の巻紙を奥へよける。"""
    import craft as c
    base=room.dish
    for roll in room.root.children:
        if roll.name.startswith('Letter • roll') and roll.location.x>.0:
            roll.location.x=.548
            roll.location.y=.221
            roll.rotation_euler.z=-.04
            roll.scale.x=.662
    mesh=next(o for o in base.children if o.name.startswith('Stirred pumice'))
    rng=random.Random(179)
    def height(x,y):
        r=sqrt(x*x+y*y)
        h=.02858-.0042*min(1.,r/.049)**3+.004*(r/.094)**5
        t=_ease(.041,.066,r)
        h+=t*(.00036*cos(139.*x+27.*y)+.00023*sin(59.*x-193.*y))
        # 一度強く掻いた円弧の両脇に寄った粒を、鎌状の筋として残す。
        for ox,oy,r0 in ((.013,.011,.072),(.013,.011,.078),(-.024,.013,.095)):
            d=sqrt((x-ox)**2+(y-oy)**2)-r0
            h+=t*.00065*(.86*exp(-((d+.00251)/.0017)**2)-exp(-(d/.00137)**2))
        return h
    for p in mesh.data.vertices:
        x,y=p.co.xy
        p.co.z=height(x,y)+rng.uniform(-.000073,.000066)
    mesh.data.update()
    colors=[(.61,.453,.252),(.48,.339,.173),(.174,.107,.058),(.631,.496,.346)]
    mats=[s.pigment("Tripoli • grit",color,rough=.502)[0] for color in colors]
    v,f,mix=[],[],[]
    for i in range(4527):
        a=tau*rng.random()
        radius=sqrt(rng.uniform(.048**2,.093**2))
        x,y=radius*cos(a),radius*sin(a)
        z=height(x,y)-.000075
        scale=.000061+.000397*rng.random()**2.68
        if abs(x)<.017:
            scale*=.63
        k=len(v)
        for j in range(5):
            a+=1.257
            w=scale*rng.uniform(.751,1.164)
            v.append((x+w*cos(a),y+w*.764*sin(a),z))
            f.append((k+j,k+(j+1)%5,k+5))
        v.append((x+.367*scale,y-.082*scale,z+scale*rng.uniform(.641,1.334)))
        mix.append(rng.choices(range(4),weights=[.372,.224,.097,.307])[0])
    o=c.mesh("Loose emery • grains",v,f,mats[0],base)
    for m in mats[1:]:
        o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index",np.repeat(np.asarray(mix,dtype='i'),5))
