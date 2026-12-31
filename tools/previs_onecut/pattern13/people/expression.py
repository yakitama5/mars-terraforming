"""角膜と眼瞼を顔の曲面に合わせて組む。目線は両眼別の収束、まばたきは上下別の運動。"""
from math import sin,cos,sqrt,atan2,exp,pi,radians
from mathutils import Vector,Matrix,Quaternion
import numpy as np
import bpy
import stage as s
import craft as c
from clock9 import smooth,blend
from people.features import sculpture,heights

X,Y,Z=Vector((1.,0.,0.)),Vector((0.,1.,0.)),Vector((0.,0.,1.))


def complexion(actor):
    """肌の面には顔料の金属反射を残さない。起毛の毛先と脂のある皮膚で粗さを変える。"""
    person=actor.person
    me=actor.body.data
    co=np.empty(3*len(me.vertices),'f')
    me.vertices.foreach_get('co',co)
    x,y,z=co.reshape((-1,3)).T
    neck=np.clip((z-(1.454 if person=='navigator' else 1.406))/.056,0.,1.)
    age=np.clip((1.564-z)/.026,0.,1.)*np.clip((-y-.035)*18.,0.,1.)*neck
    for key,vals in [('temple',neck),('beard',age)]:
        a=me.attributes.new(key,'FLOAT','POINT')
        a.data.foreach_set('value',np.array(vals,dtype='f'))
    mat=me.materials[0]
    bs=mat.node_tree.nodes.get("Principled BSDF")
    def original(name):
        return bs.inputs[name].links[0].from_socket
    def mad(x,y,z):
        return s.mathnode(mat,'MULTIPLY_ADD',x,y,z)
    def times(v,f):
        return s.mathnode(mat,'MULTIPLY',v,f)
    crown=s.channel(mat,'Attribute',attribute_name='temple',port=2)
    chin=s.channel(mat,'Attribute',attribute_name='beard',port=2)
    coords=s.node(mat,'TexCoord').outputs['Generated']
    cells=s.noise(mat,s.vec(mat,'MULTIPLY',coords,(.5,.21,1.)),2181.,4.,.614,.362)
    hairs=s.noise(mat,s.vec(mat,'MULTIPLY',coords,(1.,.58,.32)),2489.,5.,.628,.61)
    hilite=s.vec(mat,'MULTIPLY',original('Base Color'),mad(chin,-.28 if person=='navigator' else -.035,1.))
    dye=mad(hairs,.46,.76)
    s.feed(mat,bs,'Base Color',s.vec(mat,'MULTIPLY',hilite,mad(chin,mad(dye,1.,-1.),1.)))
    metal=times(original("Metallic"),mad(crown,-.982,1.))
    s.feed(mat,bs,'Metallic',metal)
    rough=mad(original('Roughness'),.346,mad(cells,.163,.324))
    s.feed(mat,bs,'Roughness',mad(chin,.216,rough))
    s.feed(mat,bs,'Specular IOR Level',mad(crown,-.174,.403))
    bump=s.node(mat,'Bump')
    s.feed(mat,bump,'Normal',original('Normal'))
    s.feed(mat,bump,'Strength',mad(crown,.185,.187))
    s.feed(mat,bump,'Distance',.00034)
    s.feed(mat,bump,'Height',mad(chin,mad(hairs,1.,times(cells,-1.)),cells))
    s.feed(mat,bs,'Normal',bump.outputs[0])


def cornea(node,nav):
    m,bs,p=s.pigment('Iris • limbus',rough=.254)
    vec=s.node(m,'TexCoord',object=node).outputs["Object"]
    xy=s.vec(m,'MULTIPLY',vec,(1./.0086,0.,1./.0086))
    r=s.channel(m,'VectorMath',xy,operation='LENGTH',port=1)
    direction=s.vec(m,'NORMALIZE',xy)
    coal=(.0018,.0014,.0012)
    hazel=(.057,.036,.018) if nav else (.089,.083,.071)
    ring=(.009,.006,.004) if nav else (.021,.023,.026)
    iris=s.ramp(m,r,[(.0,coal),(.339,coal),(.366,(.045,.021,.009)),
           (.436,hazel),(.625,ring),(.673,(.024,.016,.013)),
           (.704,(.101,.084,.068)),(.937,(.147,.121,.099))])
    threads=s.noise(m,direction,56.,4.,.62,.24)
    fleck=s.ramp(m,r,[(.0,(.04,)*3),(.331,(.17,)*3),(.421,(3.8,)*3),
                       (.593,(2.03,)*3),(.688,(.127,)*3),(1.,(.012,)*3)])
    shade=s.mathnode(m,'MULTIPLY_ADD',fleck,s.mathnode(m,'SUBTRACT',threads,.49),1.)
    edge=s.channel(m,'Attribute',attribute_name='margin',port=2)
    damp=s.mathnode(m,'MULTIPLY_ADD',edge,.66,.315)
    s.feed(m,bs,"Base Color",s.vec(m,'MULTIPLY',iris,s.mathnode(m,'MULTIPLY',shade,damp)))
    s.feed(m,bs,"Specular IOR Level",.163)
    s.feed(m,bs,"IOR",1.356)
    s.feed(m,bs,"Coat Weight",.092)
    s.feed(m,bs,"Coat Roughness",.123)
    return m


def lid_material(nav, sign):
    m,bs,p=s.pigment("Lid rim • water line")
    flake=s.noise(m,p,1124.,5.,.57,.306)
    skin=(.251,.094,.059) if nav else (.326,.143,.085)
    skin=tuple(t*(.79 if sign==1 else 1.) for t in skin)
    edge=s.channel(m,'Attribute',attribute_name='margin',port=2)
    rgb=s.ramp(m,edge,[(.0,(.058,.017,.009)),(.057,(.031,.011,.006)),
        (.103,(.137,.055,.042)),(.324,skin),(.75,tuple(t*.88 for t in skin)),(1.,skin)])
    gain=s.mathnode(m,'MULTIPLY_ADD',flake,.37,.813)
    s.feed(m,bs,"Base Color",s.vec(m,'MULTIPLY',rgb,gain))
    s.feed(m,bs,"Roughness",s.mathnode(m,'MULTIPLY_ADD',edge,.351,.297))
    s.bump(m,bs,flake,.000096,.222)
    alpha=s.ramp(m,edge,[(.04,(1.,)*3),(.237,(.927,)*3),(.621,(.32,)*3),(.966,(0.,)*3)])
    beam=s.channel(m,'MixShader',alpha,s.channel(m,'BsdfTransparent'),bs.outputs[0])
    s.feed(m,m.node_tree.nodes.get('Material Output'),0,beam)
    return m


def strip(name,grid,closed,dilate,shade,mat,root):
    coords=np.array(grid,dtype='f')
    part=s.grid(name,coords,mat,parent=root)
    amt=part.data.attributes.new("margin","FLOAT","POINT")
    amt.data.foreach_set('value',np.array(shade,dtype='f').ravel())
    part.shape_key_add(name='Rest')
    keys=[]
    for label,surface in [('Blink',closed),('Surprise',dilate)]:
        shape=part.shape_key_add(name=label)
        shape.data.foreach_set("co",np.array(surface,dtype='f').ravel())
        keys.append(shape)
    return keys


class Eye:
    def __init__(self,root,tree,pivot,side,nav):
        self.keys=[]
        self.side=side
        self.center=pivot.copy()
        self.origin=pivot+Vector((0.,.0133,0.))
        self.pupil=s.obj("Iris • "+side,parent=root)
        self.pupil.location=self.origin
        self.pupil.rotation_mode='QUATERNION'
        self.pupil.rotation_quaternion=Quaternion(Z,pi)
        pigment=cornea(self.pupil,nav)
        self.sgn=1. if side=='L' else -1.
        source=pivot.z
        width=.01308
        u=np.linspace(-.999,.999,73)
        x=pivot.x+u*width
        slope=-.00049*u*self.sgn+.00012*np.sin(3.3*u*self.sgn)
        arch=np.maximum(0.,1.-u*u)**.754
        # 眼瞼の裏面を実測し、両端は目頭、目尻の皮膚に接続。
        zz=np.linspace(source-.014,source+.014,57)
        front=heights(tree,x,zz)
        def y_at(z):
            k=np.clip((z-zz[0])/.0005,0.,55.999)
            i=k.astype(int)
            return front[i,range(len(x))]*(1.-k+i)+front[i+1,range(len(x))]*(k-i)
        def surface(z,amount=1.):
            sclera=pivot.y+.63*(.0197-np.sqrt(np.maximum(.000001,.0197**2-(width*u)**2-(z-source)**2)))
            sclera+=.00147*u*self.sgn
            return np.minimum(y_at(z)-.000263*amount,sclera)
        def shape(shut,high):
            rest=source+slope
            upper=rest+arch*(.00318+.00127*high-.00483*shut)
            lower=rest+arch*(-.00217-.00037*high+.000723*shut)
            parts=[]
            def mesh(v):
                return np.stack(v,axis=1)
            globe=[]
            for t in np.linspace(0.,1.,19):
                z=lower*(1.-t)+upper*t
                globe.append(mesh([x,surface(z),z]))
            parts.append(globe)
            for h,edge in ((1.,upper),(-1.,lower)):
                band=[]
                for f in np.linspace(0.,1.,14):
                    z=edge+h*((.0089 if h>0 else .0068)*f-.00018)*(.52+.48*arch)
                    tie=f*f*(3.-2.*f)
                    y0=y_at(z)
                    curve=surface(edge)-(.00023+.000488*sin(pi*f))*arch
                    y=np.minimum(y0-.000268,curve*(1.-tie)+y0*tie)
                    y+=.000794*(f**7+(np.abs(u)**12))-.00018
                    band.append(mesh([x,y,z]))
                if h<0:band=band[::-1]
                parts.append(band)
            return parts
        normal=shape(0.,0.)
        closed=shape(1.,0.)
        wide=shape(0.,1.)
        for i,mat in enumerate((pigment,lid_material(nav,1),lid_material(nav,-1))):
            v=np.linspace(0.,1.,len(normal[i]))[:,None]
            if not i: edge=(.078+.832*np.sin(v*pi)**.673)*arch[None,:]**.56
            else:edge=(1.-v if i==2 else v)+np.zeros_like(arch)
            self.keys.append(strip(("Sclera","Upper lid","Lower lid")[i],normal[i],
                                   closed[i],wide[i],edge,mat,root))

    def pose(self,g,local,blink,wonder):
        q=(local-self.origin).normalized() if local is not None else -Y
        goal=Vector((max(-.595,min(.595,q.x)),min(-.526,q.y),max(-.394,min(.43,q.z))))
        quat=goal.to_track_quat('Y','Z')
        if quat.dot(self.pupil.rotation_quaternion)<0.:quat.negate()
        self.pupil.rotation_quaternion=quat
        if g is not None:s.key(self.pupil,g,"rotation_quaternion")
        for shut,open_ in self.keys:
            shut.value=blink
            open_.value=wonder*(1.-blink)
            if g is not None:
                s.key(shut,g,'value')
                s.key(open_,g,'value')


class Expression:
    def __init__(self,actor):
        nav=actor.person=='navigator'
        complexion(actor)
        self.root=s.obj("Gaze • sockets",parent=actor.root)
        self.root.rotation_mode='QUATERNION'
        tree=sculpture(actor.body)
        self.eyes=[Eye(self.root,tree,pivot,side,nav) for side,pivot in actor.sides.items()]

    def play(self,g,matrix,gaze,blink,wonder):
        self.root.location=matrix.translation
        self.root.rotation_quaternion=matrix.to_quaternion()
        if g is not None:s.key(self.root,g,'location','rotation_quaternion')
        point=matrix.inverted()@Vector(gaze) if gaze is not None else None
        for eye in self.eyes:
            shut=blink.get(eye.side,0.) if isinstance(blink,dict) else blink
            eye.pose(g,point,shut,wonder)
