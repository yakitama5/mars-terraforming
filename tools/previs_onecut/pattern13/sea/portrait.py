"""航海士。前腕と一緒に動く袖の折返しと、灯へ向けたときに開く瞼。"""
from math import cos, sin, tau

import bmesh
import numpy as np
import stage as s


def border():
    m,bs,_=s.pigment('Sleeve • wool binding',rough=.788)
    p=s.node(m,'Attribute',attribute_name='Watch warp').outputs['Vector']
    lint=s.noise(m,p,978.,3.85,.61,.312)
    dye=s.ramp(m,lint,[(.13,(.006,.009,.019)),(.51,(.021,.033,.059)),
                      (.78,(.051,.068,.096))])
    s.feed(m,bs,'Base Color',dye)
    s.feed(m,bs,'Specular IOR Level',.164)
    s.feed(m,bs,'Sheen Weight',.117)
    s.feed(m,bs,'Sheen Tint',(.118,.164,.25,1.))
    s.bump(m,bs,lint,.000194,.53)
    return m


def cambric():
    """折り込んだ亜麻。谷と、手首に接する内側に繊維同士の遮蔽を残す。"""
    m,bs,_=s.pigment('Sleeves • gathered linen',rough=.84)
    p=s.node(m,'Attribute',attribute_name='Navigator local').outputs['Vector']
    gather=s.node(m,'Attribute',attribute_name='Hem depth').outputs['Fac']
    nap=s.noise(m,p,1318.,3.,.59,.264)
    mottling=s.noise(m,p,239.,3.,.54,.477)
    flax=s.ramp(m,mottling,[(.19,(.062,.04,.019)),(.53,(.18,.127,.078)),
                             (.792,(.328,.282,.208))])
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',flax,gather))
    s.feed(m,bs,'Specular IOR Level',.124)
    s.bump(m,bs,nap,.000211,.571)
    return m


def cuffs(actor):
    """切断面の細い三角形を袖の内へ倒し、上から閉じた二重の縁布で包む。"""
    mesh=actor.body.data
    mesh.materials.append(cambric())
    flax=len(mesh.materials)-1
    mesh.materials.append(border())
    wool=len(mesh.materials)-1
    cloth=bmesh.new()
    cloth.from_mesh(mesh)
    weights=cloth.verts.layers.deform.verify()
    depth=cloth.verts.layers.float.new('Hem depth')
    for side in ('Right','Left'):
        bone=side+'ForeArm'
        group=actor.body.vertex_groups[bone].index
        wrist=actor.initial[side+'Hand']
        up=(wrist-actor.initial[bone]).normalized()
        left=up.orthogonal().normalized()
        top=up.cross(left)
        for vertex in cloth.verts:
            d=vertex.co-wrist
            h=d.dot(up)
            if not -.032<h<.015 or d.length>.103:
                continue
            radial=d-up*h
            fade=max(0.,min(1.,(h+.032)/.027))
            # 外側から見える凹凸を残し、袖の断面だけを新しい折返しの下へ納める。
            vertex.co-=up*(.0145*fade)
            vertex.co-=radial.normalized()*(max(.0,radial.length-.053)*fade)
        count=152
        offset=1.767 if side=='Left' else .0
        for slot,section in (
                (wool,[(-22.,50.),(-14.5,56.),(-9.3,60.),(-6.,61.3),(-3.,61.5),
                       (-2.2,61.1),(-1.4,61.52),(1.7,61.),(3.8,59.4),(4.56,55.),
                       (3.7,49.9),(-6.,48.7)]),
                (flax,[(-4.,45.),(.27,51.4),(1.13,51.8),(3.2,49.4),(4.7,47.5),
                       (4.8,46.2),(4.,44.9),(3.1,43.4),(4.3,42.1),
                       (9.6,41.2),(13.7,39.7),(14.9,38.6),(13.8,37.7),
                       (14.3,37.4),(16.2,37.),(17.1,35.6),(16.8,33.),
                       (15.3,31.6),(12.,30.8),(4.,28.),(-7.1,26.8),(-12.,35.)])):
            rings=[]
            for h,r in section:
                ring=[]
                for j in range(count):
                    a=tau*j/count
                    direction=cos(a)*left+sin(a)*top
                    warp=.81*cos(3.*a+.324)+.392*sin(7.*a)+.167*cos(11.*a)
                    z=h+.71*sin(4.*a)+.354*cos(5.*a+.249)+.09*warp
                    fold=1.
                    if slot==flax:
                        # 平織りのシャツを外套に収めた寄せと、切り替えの縫い代。
                        u=a+offset
                        k=13.*u+.77*sin(3.*u)+.76*sin(5.*u)-.043*h
                        pleat=sin(k)+.412*cos(2.*k+.524)
                        p=max(.0,min(1.,(r-27.)/5.,(51.5-r)/6.,(h+1.)/6.))
                        z+=p*(1.772*sin(3.*u+.97)+.677*cos(7.*u)+.793*pleat)
                        warp+=p*(.81*sin(5.*u)+1.36*pleat)
                        fold=max(.138,min(1.,(r-28.)/6.2,(51.1-r)/5.5,(h+.5)/7.))
                        fold*=1.+.223*p*pleat
                    point=wrist+.001*((r+warp)*direction+z*up)
                    v=cloth.verts.new(point)
                    v[weights][group]=1.
                    v[depth]=fold
                    ring.append(v)
                rings.append(ring)
            for a,b in zip(rings,rings[1:]+rings[:1]):
                for j in range(count):
                    k=(j+1)%count
                    face=cloth.faces.new((a[j],a[k],b[k],b[j]))
                    face.material_index=slot
                    face.smooth=True
    cloth.normal_update()
    cloth.to_mesh(mesh)
    cloth.free()
    mesh.update()


def salt_air(actor):
    """航海士の顔。船尾灯に近い鼻梁の彩度を下げ、頬と眉間に細かな凹凸を残す。"""
    me=actor.body.data
    p=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',p.ravel())
    x,y,z=p.T
    def field(name,points):
        attr=me.attributes.new(name,'FLOAT','POINT')
        attr.data.foreach_set('value',points.astype('f'))
    field('Bridge',np.exp(-((x/.027)**2+((z-1.573)/.037)**2+((y+.144)/.031)**2)))
    field('Windward',np.clip((1.677-z)*42.,0.,1.)*np.clip((z-1.482)*24.,0.,1.)
          *np.clip((-y-.037)*17.,0.,1.))
    q=me.attributes.new('Navigator local','FLOAT_VECTOR','POINT')
    q.data.foreach_set('vector',p.ravel())
    m=me.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    normal=bs.inputs['Normal'].links[0].from_socket
    color=bs.inputs['Base Color'].links[0].from_socket
    position=s.channel(m,'Attribute',attribute_name=q.name,port=1)
    skin=s.channel(m,'Attribute',attribute_name='Windward',port=2)
    bridge=s.channel(m,'Attribute',attribute_name='Bridge',port=2)
    tint=s.vec(m,'ADD',(1.,1.,1.),s.vec(m,'MULTIPLY',bridge,(-.161,.117,.139)))
    grain=s.noise(m,position,1681.,2.69,.586,.191)
    mottled=s.noise(m,position,229.,4.26,.583,.349)
    change=s.mathnode(m,'MULTIPLY_ADD',mottled,.749,-.366)
    shade=s.mathnode(m,'MULTIPLY_ADD',skin,change,1.)
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',color,s.vec(m,'MULTIPLY',tint,shade)))
    bump=s.node(m,'Bump')
    s.feed(m,bump,'Normal',normal)
    s.feed(m,bump,'Height',s.mathnode(m,'MULTIPLY_ADD',mottled,.642,grain))
    s.feed(m,bump,'Distance',.000166)
    s.feed(m,bump,'Strength',s.mathnode(m,'MULTIPLY',skin,.583))
    s.feed(m,bs,'Normal',bump.outputs[0])


def sockets(actor):
    """新しい角膜の裏に当たる顔の起伏を眼窩に納める。上下の瞼の縫合線は動かさない。"""
    from sea.wool import gate
    p=actor.body.data
    co=np.empty((len(p.vertices),3),'f')
    p.vertices.foreach_get('co',co.ravel())
    x,y,z=co.T
    height=(z-1.615)/.0081
    radius=np.hypot((np.abs(x)-.0318)/.0151,height)
    mask=gate(radius,1.167,.572)*gate(y,-.086,-.104)
    y+=.00382*mask
    p.vertices.foreach_set('co',co.ravel())
    p.update()


def forehead(actor):
    """航海帽の縁と瞼を残し、照準を探す眉間と星を捉えた眉の峰を別々に動かす。"""
    from clock9 import ease
    from sea.wool import gate
    obj=actor.body
    data=obj.data
    base=np.empty((len(data.vertices),3),'f')
    data.vertices.foreach_get('co',base.ravel())
    x,y,z=base.T
    a=np.abs(x)
    skin=gate(-y,.057,.101)*gate(a,.077,.047)
    skin*=gate(z,1.6225,1.632)*gate(z,1.665,1.646)*gate(z+.41*y,1.606,1.595)
    inner=np.exp(-np.square((a-.021)/.024))
    upper=skin*np.exp(-np.square((a-.032)/.033))
    def shape(label,dx,dy,dz):
        key=obj.shape_key_add(name=label,from_mix=False)
        p=base+np.stack((np.sign(x)*dx,dy,dz),axis=1)
        key.data.foreach_set('co',p.astype('f').ravel())
        return key
    knit=shape('Brow • bearing',-.0019*inner*skin,-.00071*upper,-.00193*upper)
    reach=shape('Brow • star',.00057*inner*skin,-.00086*upper,.00364*upper)
    def animate(g):
        knit.value=.86*(ease(1451.,1466.,g)-ease(1470.,1479.,g))+.74*(ease(1499.,1506.,g)-ease(1557.,1566.,g))
        reach.value=.24*(ease(1434.,1449.,g)-ease(1452.,1463.,g))+.95*(ease(1472.,1483.,g)-ease(1494.,1503.,g))
        reach.value+=.52*(ease(1563.,1573.,g)-ease(1581.,1590.,g))
        s.key(knit,g,'value')
        s.key(reach,g,'value')
    return animate


def light_in_eyes(actor):
    """横顔で見える眼裂を広げ、目頭・目尻と閉じる形状は元の顔に残す。"""
    if actor.face is None:
        return
    for eye in actor.face.eyes:
        for kind,(_,wide) in enumerate(eye.keys):
            coords=np.empty((len(wide.data),3),'f')
            wide.data.foreach_get('co',coords.ravel())
            row,column=np.divmod(np.arange(len(coords)),73)
            u=(column-36.)/36.
            arch=np.maximum(0.,1.-u*u)**.741
            if kind==0:
                upper=row/18.
                lower=1.-upper
                advance=.00058+.00041*np.sin(upper*np.pi)
            else:
                f=(row if kind==1 else 13-row)/13.
                edge=np.square(1.-f)*(1.+2.*f)
                upper=edge if kind==1 else .0
                lower=edge if kind==2 else .0
                advance=.00065*edge
            coords[:,2]+=arch*(.00373*upper-.000811*lower)
            coords[:,1]-=arch*advance
            wide.data.foreach_set('co',coords.ravel())


def reflected_light(actor):
    """星を見上げるときは青い点、灯へ戻ったときだけ角膜に炎が反射する。"""
    from clock9 import smooth
    lamps=[]
    if actor.face is not None:
        objs=[o for o in actor.face.root.children if o.name.startswith('Sclera')]
        for eye in actor.face.eyes:
            ob=min(objs,key=lambda o:abs(o.data.vertices[36].co.x-eye.center.x))
            mat=ob.data.materials[0]
            bs=next(x for x in mat.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
            pos=s.node(mat,'TexCoord',object=eye.pupil).outputs['Object']
            pigment=bs.inputs['Base Color'].links[0].from_socket
            margin=s.channel(mat,'Attribute',attribute_name='margin',port=2)
            def point(x,z,w,h):
                q=s.vec(mat,'MULTIPLY',s.vec(mat,'SUBTRACT',pos,(x,0.,z)),(1./w,0.,1./h))
                rr=s.channel(mat,'VectorMath',q,q,operation='DOT_PRODUCT',port=1)
                return s.mathnode(mat,'EXPONENT',s.mathnode(mat,'MULTIPLY',rr,-1.))
            reflected=.00174 if eye.side=='L' else -.00147
            a=point(reflected,.000464,.001150,.00122)
            b=point(reflected,.000601,.00157,.00166)
            glint=s.mathnode(mat,'MULTIPLY_ADD',a,3.16,s.mathnode(mat,'MULTIPLY',b,.234))
            tint=s.node(mat,'RGB')
            rgb=s.vec(mat,'MULTIPLY',tint.outputs[0],s.mathnode(mat,'MULTIPLY',glint,margin))
            glow=s.vec(mat,'ADD',rgb,s.vec(mat,'MULTIPLY',pigment,(.354,)*3))
            s.feed(mat,bs,'Emission Color',glow)
            lamps.append((eye.side,bs.inputs['Emission Strength'],tint.outputs[0]))
    def key(g,blink):
        t=smooth(1561.,1571.,g)
        for side,energy,tint in lamps:
            tint.default_value=(.62+.38*t,.851-.23*t,1.-.694*t,1.)
            energy.default_value=(1.012+.651*t)*smooth(.56,.06,blink[side])
            s.key(energy,g,'default_value')
            s.key(tint,g,'default_value')
    return key
