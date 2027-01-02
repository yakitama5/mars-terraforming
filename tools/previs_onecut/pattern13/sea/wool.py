"""濡れた濃紺のウール。袖山から肘に集まる襞は曲げ角で深さを変える。"""
import numpy as np
import stage as s


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-6)


def gate(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def felt(mesh,co):
    """目深にかぶった船員帽。折り返しを残して細い畝を縮絨し、左の縫い目から頭頂をたるませる。"""
    x,y,z=co.T
    h=z+.41*y
    brim=gate(h,1.605,1.618)
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    i,j=edges.T
    a,b=np.r_[i,j],np.r_[j,i]
    take=np.where(brim>0.)[0]
    table=np.full(len(x),-1,'i')
    table[take]=np.arange(len(take))
    keep=brim[a]>0.
    u,v=table[a[keep]],b[keep]
    degree=np.maximum(np.bincount(u,minlength=len(take)),1)
    # 交互に収縮・膨張して畝の大きさまで平滑化。縁から下、耳、髪は元の頂点を保つ。
    model=co.astype(float)
    for rate in (.61,-.512)*8:
        local=model[v].T
        avg=np.stack([np.bincount(u,t,minlength=len(take))/degree for t in local],axis=1)
        model[take]+=rate*brim[take,None]*(avg-model[take])
    a=np.arctan2(x,-y-.019)
    crown=gate(h,1.638,1.754)
    roll=.0034*np.sin(4.*a+.58)*gate(h,1.751,1.689)
    fold=.0057*np.sin(a*3.+h*21.+np.cos(a+h*19.))
    ridge=np.exp(-np.square((h-1.694+.009*np.sin(a*2.))/.017))*fold
    scale=.976*brim[:,None]
    pad=np.stack(((roll+ridge)*np.sin(a)+.015*crown,
                  -(roll+ridge)*np.cos(a)+.008*crown,
                  -.0054*crown+.00086*np.cos(3.*a+1.91)*gate(h,1.738,1.671)),axis=1)
    return scale*(model-co+pad),brim


def melton(obj,coords,weight,brim):
    me=obj.data
    region=me.attributes.new('Watch cloth','FLOAT','POINT')
    region.data.foreach_set('value',weight.astype('f'))
    # 皮膚、皮帯、釦は旧8Kテクスチャの質感を残す。
    point=me.attributes.new('Watch warp','FLOAT_VECTOR','POINT')
    point.data.foreach_set('vector',coords.astype('f').ravel())
    m=me.materials[0]
    bs=m.node_tree.nodes.get('Principled BSDF')
    p=s.node(m,'Attribute',attribute_name='Watch warp').outputs["Vector"]
    w=s.node(m,'Attribute',attribute_name='Watch cloth').outputs['Fac']
    def mad(v,a,b):
        return s.mathnode(m,'MULTIPLY_ADD',v,a,b)
    def mix(v,a,b):
        return mad(v,s.mathnode(m,'SUBTRACT',b,a),a)
    def grad(name):
        return bs.inputs[name].links[0].from_socket
    warp=s.noise(m,s.vec(m,'MULTIPLY',p,(1.24,.84,.44)),826.,4.7,.626,.33)
    weft=s.noise(m,s.vec(m,'MULTIPLY',p,(.47,.57,1.46)),763.,4.8,.53,.416)
    tufts=s.noise(m,s.vec(m,'MULTIPLY',p,(1.,1.,.59)),91.,4.1,.553,.264)
    wool=s.noise(m,p,22.,4.7,.54,.3)
    shaft=mad(warp,.61,mad(weft,.39,0.))
    nap=mad(tufts,.3,mad(shaft,.7,0.))
    intensity=mad(nap,1.25,mad(wool,.42,.015))
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',grad('Base Color'),mix(w,1.,intensity)))
    s.feed(m,bs,'Metallic',s.mathnode(m,'MULTIPLY',grad('Metallic'),mad(w,-.89,1.)))
    s.feed(m,bs,'Roughness',mix(w,grad('Roughness'),mad(nap,.273,.632)))
    s.feed(m,bs,'Specular IOR Level',mix(w,grad('Specular IOR Level'),.123))
    s.feed(m,bs,'Sheen Weight',mad(w,.071,0.))
    s.feed(m,bs,'Sheen Roughness',.784)
    s.feed(m,bs,'Sheen Tint',(.136,.248,.39,1.))
    s.feed(m,bs,'Coat Weight',s.mathnode(m,'MULTIPLY',w,mad(wool,.023,.002)))
    s.feed(m,bs,'Coat Roughness',.524)
    comb=s.node(m,'Bump')
    s.feed(m,comb,'Height',nap)
    s.feed(m,comb,'Distance',.000637)
    s.feed(m,comb,'Strength',mad(w,.662,0.))
    s.feed(m,comb,'Normal',grad('Normal'))
    s.feed(m,bs,'Normal',comb.outputs[0])

    # 8Kの染めむらは残し、収縮した表面だけ裏返しの織り目より毛羽を強くする。
    attr=me.attributes.new('Felt nap','FLOAT','POINT')
    attr.data.foreach_set('value',brim.astype('f'))
    cap=s.node(m,'Attribute',attribute_name='Felt nap').outputs['Fac']
    dye=s.vec(m,'ADD',(1.,1.,1.),s.vec(m,'MULTIPLY',cap,(.39,-.091,-.45)))
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',grad('Base Color'),dye))
    for node in list(m.node_tree.nodes):
        if node.type=='NORMAL_MAP':
            inlet=node.inputs['Strength']
            previous=inlet.links[0].from_socket if inlet.is_linked else inlet.default_value
            s.feed(m,node,'Strength',s.mathnode(m,'MULTIPLY',previous,mad(cap,-.836,1.)))


class Sleeves:
    def __init__(self,actor):
        obj=actor.body
        mesh=obj.data
        co=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',co.ravel())
        at=actor.initial
        x,y,z=co.T
        cloth=gate(z,.959,1.12)*gate(z,1.459,1.391)*gate(np.abs(x),.021,.047)
        cloth*=np.maximum(gate(-y,.119,.067),gate(np.abs(x),.086,.142))
        slim=np.zeros_like(co)
        creases={}
        self.wrist={}
        for side,name in [('R','Right'),('L','Left')]:
            a,b,c=[np.array(at[name+label]) for label in ('Arm','ForeArm','Hand')]
            delta=co-b
            tangent=unit(c-a)
            along=delta@tangent
            axis=b+along[:,None]*((b-a)/float((b-a)@tangent))
            wrist=b+along[:,None]*((c-b)/float((c-b)@tangent))
            centre=axis+(wrist-axis)*gate(along,-.057,.061)[:,None]
            radial=co-centre
            radial-=((radial@tangent)[:,None])*tangent
            radius=np.linalg.norm(radial,axis=1)
            normal=unit(radial)
            cross=unit(np.cross(tangent,(.0,-1.,.0)))
            angle=np.arctan2(normal@cross,normal@np.cross(cross,tangent))
            # 袖口の内側は裏地と接いであるので太さを変えない。
            mask=(gate(along,-.263,-.128)*gate(along,.157,.089)*gate(radius,.138,.089)*
                  gate(radius,.028,.048)*gate(np.abs(x),.158,.21))
            cloth=np.maximum(cloth,mask)
            taper=gate(radius,.048,.077)*(.0174+.0026*np.cos(angle+.33))
            drag=along+.014*np.sin(angle*2.+along*12.)+.005*np.cos(3.*angle-.907)
            ridges=0.
            for j,(p,r,h) in enumerate([(-.142,.017,.005),(-.071,.012,.0082),(-.036,.011,.0067),
                                           (.013,.009,.0096),(.041,.011,.0077),(.089,.018,.0071)]):
                d=drag-p+.009*np.sin(angle-.931*j)+.011*np.cos(1.5*j+3.*angle)
                rise=np.exp(-np.square(d/r))
                tuck=np.exp(-np.square((d+.013)/(.67*r)))
                ridges+=(.68+.39*np.cos(angle+j*.741))*h*(rise-.68*tuck)
            slim+=((-.855*taper+.27*ridges)*mask)[:,None]*normal
            creases[side]=(.73*ridges*mask)[:,None]*normal
            # 外套と中のシャツを手首手前で重ねる。屈曲側だけ縫い代を引く。
            axis=unit(c-b)
            along=(co-c)@axis
            offset=co-c-along[:,None]*axis
            reach=gate(along,-.132,-.021)*gate(np.linalg.norm(offset,axis=1),.11,.085)
            reach*=gate(along,.054,.025)
            u=unit(np.cross(axis,(0.,0.,1.)))
            v=np.cross(axis,u)
            slim-=reach[:,None]*axis*(.045 if side=='R' else .037)
            # 伸縮の小さな織物。手甲が袖口を押す分、反対側が少し下がる。
            self.wrist[side]=name,[(d,-.51*(reach*(offset@d))[:,None]*axis) for d in (u,v)]
        # 既存の頂点を保ち、前腕を曲げたときの布の寄りだけを追加する。
        crown,brim=felt(mesh,co)
        fitted=(co+slim+crown).astype("f")
        mesh.vertices.foreach_set('co',fitted.ravel())
        mesh.update()
        obj.shape_key_add(name='Overcoat')
        self.keys={}
        for side,delta in creases.items():
            key=obj.shape_key_add(name='Elbow • '+side,from_mix=False)
            key.data.foreach_set('co',(fitted+delta).ravel())
            self.keys[side]=key
        for side,(name,shape) in self.wrist.items():
            for i,(d,delta) in enumerate(shape):
                key=obj.shape_key_add(name='Linen • '+side+str(i),from_mix=False)
                key.slider_min=-1.
                key.data.foreach_set('co',(fitted+delta).astype('f').ravel())
                shape[i]=(d,key)
        melton(obj,co,np.maximum(brim,cloth),brim)

    def flex(self,actor,g,grip):
        from mathutils import Vector
        for side,(name,shape) in self.wrist.items():
            hand=grip.upper if side=='R' else grip.lower
            palm=Vector((-4.,55.,56.) if side=='R' else (-24.,39.,-43.))
            relative=actor.frame[name+'ForeArm'].to_quaternion().inverted()@grip.root.rotation_quaternion
            bend=relative@hand.rotation_euler.to_quaternion()@palm.normalized()
            for axis,k in shape:
                k.value=float(np.dot(axis,bend))
                s.key(k,g,'value')
        for side,shape in self.keys.items():
            a,b,c=[actor.landmark(name+'.'+side) for name in ('shoulder','elbow','wrist')]
            cos=(b-a).normalized().dot((c-b).normalized())
            shape.value=float(gate(cos,.96,-.21))
            s.key(shape,g,'value')
