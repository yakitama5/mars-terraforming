"""平芯の両端に立つ油の炎。光量の異なる層を同じ上昇気流に沿って巻き込む。"""
import bpy
from clock9 import smooth
import stage as s


def cells(root,receivers):
    """2.2 mmの吹きガラスの内層。中心に大きな不純物を作らず、縦に引いた気泡を散らす。"""
    from math import pi, sin, cos, tau
    from random import Random
    from mathutils import Vector
    import craft as c

    air=bpy.data.materials.new("Oil lamp • seeds")
    air.use_nodes=True
    air.node_tree.nodes.clear()
    void=s.node(air,'BsdfGlass')
    s.feed(air,void,'Color',(.986,.993,.997,1.))
    s.feed(air,void,'Roughness',.062)
    s.feed(air,void,'IOR',1./1.501)
    s.feed(air,s.node(air,'OutputMaterial'),'Surface',void.outputs[0])
    rng=Random(121206)
    p,faces=[],[]
    for i in range(447):
        a=rng.uniform(-pi,pi)
        u=rng.uniform(.031,.973)
        z=.085+.181*u
        r=.069+.034*sin(u*pi)-.001094+rng.uniform(-.000126,.000126)
        radius=.000091+.000442*rng.random()**2.37
        radius*=.68 if abs(a)<.179 else 1.
        radial=Vector((sin(a),-cos(a),.0))
        across=Vector((cos(a),sin(a),.0))
        vertical=Vector((.0,.0,1.))
        length=(vertical+.59*cos(u*pi)*radial).normalized()
        length*=rng.uniform(1.09,1.93)
        centre=r*radial+z*vertical
        # 極も閉じ、内壁と外壁の間だけに空気を置く。
        stride=9
        start=len(p)
        p.append(centre+length*radius)
        for v in range(1,7):
            t=v*pi/7.
            for j in range(stride):
                b=j*tau/stride
                p.append(centre+radius*(cos(t)*length+sin(t)*(cos(b)*radial+sin(b)*across)))
                k=len(p)-1
                m=k+1 if j+1<stride else k+1-stride
                faces.append((start,k,m) if v==1 else (k-stride,k,m,m-stride))
        last=len(p)
        p.append(centre-length*radius)
        for j in range(stride):
            faces.append((last,last-stride+(j+1)%stride,last-stride+j))
    seeds=c.mesh('Stretched air • chimney',p,faces,air,root,smooth=True)
    seeds.visible_shadow=False
    receivers.objects.link(seeds)


def sheet(lamp):
    # 灯具の脇にある磨いた金具の細長い返り。輝度は芯のゆらぎに同期。
    receivers=bpy.data.collections.new("Glass • spar reflections")
    for part in lamp.root.children:
        if part.name.startswith("Handblown chimney"):
            receivers.objects.link(part)
    if len(receivers.objects)!=1:
        raise RuntimeError("ほやの反射先が一つでない")
    cells(lamp.root,receivers)
    facets=[]
    for side,source,width,high,energy in (
            (-1.,(-.316,-.154,.168),.0114,.159,.0121),
            (-1.,(-.291,-.126,.152),.0237,.071,.0047),
            (1.,(.268,-.187,.142),.0097,.115,.0063),
            (1.,(.308,-.171,.204),.0192,.183,.0091)):
        name="Streak • brass return "+str(len(facets))
        lamp_glow=s.light(name,'AREA',(1.,.621,.225),energy,source,
                          (.046*side,-.079,.166),(width,high))
        lamp_glow.data.shape='ELLIPSE'
        lamp_glow.parent=lamp.root
        lamp_glow.light_linking.receiver_collection=receivers
        lamp_glow.visible_transmission=False
        lamp_glow.visible_diffuse=False
        facets.append((lamp_glow,energy))
    m=lamp.gas.data.materials[0]
    flicker=lamp.heat.node
    mass=flicker.inputs[0].links[0].from_socket
    gas=next(node for node in m.node_tree.nodes if node.type=="EMISSION")
    hue=gas.inputs[0].links[0].from_socket
    # 油火から蝋へ渡す共通の光に触れず、横風でちぎれた低温の縁だけを銅色にする。
    edge=hue.node.inputs[1].links[0].from_node.inputs[0].links[0].from_socket
    flow=lamp.drift.node.outputs[0]
    # 奥行きにも連続させ、ほやの曲面を透かして見る薄い発光層を作る。
    n=s.node(m,'TexNoise')
    s.feed(m,n,"Vector",s.vec(m,"MULTIPLY",flow,(1.37,.67,1.21)))
    for port,v in [('Scale',2.39),('Roughness',.49),('Detail',2.3),('Distortion',.281)]:
        s.feed(m,n,port,v)
    fold=s.vec(m,'SUBTRACT',n.outputs[1],(.5,.5,.5))
    folded=s.vec(m,'ADD',flow,s.vec(m,'MULTIPLY',fold,(.247,.048,.161)))
    field=s.noise(m,s.vec(m,'MULTIPLY',folded,(3.016,.203,.937)),1.659,1.85,.472,.225)
    profile=[(.04,.132),(.312,.228),(.392,1.492),(.417,2.016),(.448,.562),
             (.489,.161),(.553,.392),(.613,1.747),(.687,2.113),(.773,.491),(.94,.261)]
    density=s.ramp(m,field,[(u,(v,)*3) for u,v in profile])
    tint=s.ramp(m,field,[(.17,(1.08,.493,.272)),(.4,(1.071,.935,.978)),
                  (.471,(1.027,.769,.481)),(.527,(1.019,.521,.363)),
                  (.621,(1.063,.837,.704)),(.684,(1.,.949,.835)),(.857,(1.06,.703,.526))])
    height=s.channel(m,'SeparateXYZ',s.node(m,'TexCoord').outputs['Generated'],port=2)
    layer=s.ramp(m,height,[(u,(v,)*3)for u,v in
                          ((0.,0.),(.124,.0),(.212,.544),(.329,1.),(.772,1.),(.963,.548))])
    press=s.node(m,'Value').outputs[0]
    alpha=s.mathnode(m,'MULTIPLY',layer,press)
    energy=s.mathnode(m,'MULTIPLY_ADD',alpha,s.mathnode(m,'SUBTRACT',density,1.),1.)
    # 平芯の上端には薄い気化層を残す。上昇流の明暗を保ちつつ芯の輝度を維持する。
    root=s.ramp(m,height,[(u,(v,)*3)for u,v in
                       ((.0,.0),(.037,.928),(.131,.611),(.218,.098),(.709,.049),(.843,.0))])
    base=s.mathnode(m,'MULTIPLY_ADD',press,root,1.)
    xy=s.vec(m,'SUBTRACT',s.node(m,'TexCoord').outputs['Generated'],(.5,.5,.0))
    xy=s.vec(m,'MULTIPLY',xy,(1.,1.,.0))
    radius=s.channel(m,'VectorMath',xy,operation='LENGTH',port=1)
    # 平芯の縁を包んで立ち上がる薄い青色の気化層。芯の幅は約26 mm。
    mouth=s.ramp(m,radius,[(u,(v,)*3)for u,v in
                        ((.0,.147),(.097,.192),(.124,.122),(.156,.0),(.18,.0))])
    ground=s.ramp(m,height,[(u,(v,)*3)for u,v in
                        ((.0,.0),(.067,.0),(.112,1.),(.152,.437),(.188,.0))])
    hem=s.mathnode(m,'MULTIPLY',mouth,s.mathnode(m,'MULTIPLY',ground,press))
    # 炎から離れる端で気体が冷え、横風に広がった流れの末端から消える。
    fray=s.mathnode(m,'MULTIPLY_ADD',field,.083,radius)
    tail=s.ramp(m,fray,[(u,(v,)*3)for u,v in
                       ((.04,.0),(.188,.0),(.243,.327),(.307,1.52),(.42,1.573))])
    loft=s.mathnode(m,'MULTIPLY_ADD',tail,s.mathnode(m,'MULTIPLY',press,-1.),1.)
    core=s.mathnode(m,'MULTIPLY',mass,s.mathnode(m,'MULTIPLY',energy,base))
    s.feed(m,flicker,0,s.mathnode(m,'MULTIPLY_ADD',loft,core,hem))
    shift=s.vec(m,'MULTIPLY',s.vec(m,'SUBTRACT',tint,(1.,1.,1.)),alpha)
    ember=s.vec(m,'MULTIPLY',(1.13,-1.306,.024),s.mathnode(m,'MULTIPLY',edge,press))
    copper=s.vec(m,'ADD',hue,ember)
    s.feed(m,gas,0,s.vec(m,'MULTIPLY',copper,s.vec(m,'ADD',(1.,1.,1.),shift)))

    def expose(g):
        # 転換の途中で油膜の発光を消し、工房側と同じ気流に戻す。
        press.default_value=(.416+.213*smooth(1635.,1656.,g)*smooth(1686.,1666.,g))*smooth(1598.,1631.,g)*smooth(1703.,1690.,g)
        for light,energy in facets:
            light.data.energy=energy*lamp.light.data.energy/2.73*smooth(1561.,1628.,g)*smooth(1698.,1664.,g)
    return expose
