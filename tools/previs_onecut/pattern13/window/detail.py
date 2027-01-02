"""光軸と横顔が同時に映る時の眼と、袖を通る腕。"""
from math import exp
import bpy
import numpy as np
import stage as s
from people.elder import smooth_vec
from clock9 import smooth


def hood(actor):
    """両腕を上げても、背に下がる頭巾が左右に裂けないよう襟から吊る。"""
    obj=actor.body
    groups=obj.vertex_groups
    limbs={groups[side+bone].index for side in ('Left','Right') for bone in ('Shoulder','Arm')}
    spine=groups['Spine2']
    band=groups.new(name='Hood • back folds')
    for vertex in obj.data.vertices:
        x,y,z=vertex.co
        if y<.084 or z<1.11 or z>1.51 or abs(x)>.225:
            continue
        region=smooth(.084,.159,y)*smooth(.225,.084,abs(x))*smooth(1.11,1.209,z)*smooth(1.51,1.417,z)
        if region<.001:
            continue
        move=0.
        for member in vertex.groups:
            if member.group in limbs:
                part=member.weight*.864*region
                member.weight-=part
                move+=part
        if move>0.:
            spine.add([vertex.index],move,'ADD')
        band.add([vertex.index],region,'REPLACE')
    crease=obj.modifiers.new('Hood • shoulder tuck','SMOOTH')
    crease.vertex_group=band.name
    crease.factor=.571
    crease.iterations=4


def crease_robe(actor):
    """骨に追従する羊毛の袖。折り返しの分量と肘へ向かう寄せじわを変える。"""
    hood(actor)
    body=actor.body.data
    pos=np.empty((len(body.vertices),3),'f')
    body.vertices.foreach_get("co",pos.ravel())
    for side,phase in (('Right',.2),('Left',1.1)):
        tip=actor.initial[side+'Hand']
        shaft=(actor.initial[side+'ForeArm']-tip).normalized()
        u=shaft.orthogonal().normalized()
        v=shaft.cross(u)
        d=pos-np.asarray(tip,'f')
        x,y,z=[d@np.asarray(axis,'f') for axis in (u,v,shaft)]
        a=np.arctan2(y,x)
        r=np.hypot(x,y)
        t=smooth_vec(.034,.059,r)*smooth_vec(.113,.09,r)
        t*=smooth_vec(-.026,-.009,z)*smooth_vec(.245,.148,z)
        edge=smooth_vec(.077,.006,z)
        band=.685*np.sin(5.*a+phase+12.*z)+.413*np.cos(9.*a-phase-5.*z)
        slope=1.51*np.cos(2.*a+phase)+.38*np.sin(4.*a-11.*z)
        pressure=.00273*np.cos(69.*z+slope+1.45*band)*(.714+.474*np.cos(3.*a-.873))
        pull=(pressure+.00344*band+.0012*np.sin(11.*a+8.*z)-.0076*edge)*t
        pull-=.0113*t*smooth_vec(.032,.092,z)*smooth_vec(.057,.084,r)
        pull-=.0048*t*np.cos(3.*a+9.*z+phase)**8*smooth_vec(.009,.076,z)
        shift=.00439*edge*t*(np.sin(3.*a+phase)+.437*np.sin(5.*a))
        pos+=(pull/np.maximum(r,.001))[:,None]*(d-z[:,None]*np.asarray(shaft,'f'))
        pos+=shift[:,None]*np.asarray(shaft,'f')
        # 仕立ての断端をプリーツの内側へ折り、吸い付いた三角片が指へ出ないようにする。
        rim=smooth_vec(-.039,-.008,z)*smooth_vec(.045,.004,z)
        rim*=smooth_vec(.123,.086,r)*smooth_vec(.022,.037,r)
        radial=d-z[:,None]*np.asarray(shaft,'f')
        radial/=np.maximum(r,.001)[:,None]
        pos-=(rim*np.maximum(.0,r+pull-.048))[:,None]*radial
        pos+=(.0096*rim)[:,None]*np.asarray(shaft,'f')
    body.vertices.foreach_set("co",pos.ravel())
    body.update()


def open_lids(eye):
    """驚きの山に合わせて瞼を開く。角膜の縁と両瞼は同じ量だけ送る。"""
    for k,(close,wide) in enumerate(eye.keys):
        for i,vertex in enumerate(wide.data):
            v,u=divmod(i,73)
            t=max(0.,1.-((u-36.)/36.)**2)
            if k==0:
                dz=(-.000873+.004603*v/18.)
                vertex.co.y-=.00163*t
            else:
                q=v if k==1 else 13-v
                dz=(.003730 if k==1 else -.000873)*exp(-.033*q*q)
                vertex.co.y-=.001832*t*exp(-.058*q*q)
            vertex.co.z+=dz*t**.752


def soften_ear(actor):
    """耳珠に焼き込まれた黒線と強い反射だけを抑え、耳輪の明暗は残す。"""
    m=actor.body.data.materials[0]
    bs=m.node_tree.nodes.get("Principled BSDF")
    pos=s.channel(m,'Attribute',attribute_name='skin_local',port=1)
    offset=s.vec(m,'SUBTRACT',pos,(-.0856,-.030,1.568))
    delta=s.vec(m,'MULTIPLY',offset,(87.,92.,62.))
    rad=s.channel(m,'VectorMath',delta,operation='LENGTH',port=1)
    mask=s.ramp(m,rad,[(0.,(.90,)*3),(.61,(.813,)*3),(1.,(.0,)*3)])
    local=s.noise(m,pos,381.,4.,.52,.21)
    tint=s.ramp(m,local,[(.13,(.168,.059,.031)),(.86,(.291,.123,.054))])
    for name,alt in [('Base Color',tint),('Normal',s.node(m,'NewGeometry').outputs['Normal'])]:
        current=bs.inputs[name].links[0].from_socket
        mix=s.node(m,'MixRGB')
        for k,source in enumerate((mask,current,alt)):
            s.feed(m,mix,k,source)
        s.feed(m,bs,name,mix.outputs[0])


def complexion(actor):
    """月光に向けた横顔。色地図と毛穴に、変形前の顔を基準とする細かな艶むらを重ねる。"""
    m=actor.body.data.materials[0]
    bs=m.node_tree.nodes.get('Principled BSDF')
    def old(name):
        return bs.inputs[name].links[0].from_socket
    def mad(x,a,b):
        return s.mathnode(m,'MULTIPLY_ADD',x,a,b)
    def mul(x,y):
        return s.mathnode(m,'MULTIPLY',x,y)
    def mask(x):
        return s.mathnode(m,'MINIMUM',1.,s.mathnode(m,'MAXIMUM',.0,x))
    def scale(source,tint,t):
        gain=s.vec(m,'ADD',(1.,)*3,s.vec(m,'MULTIPLY',t,s.vec(m,'SUBTRACT',tint,(1.,)*3)))
        return s.vec(m,'MULTIPLY',source,gain)
    p=s.channel(m,'Attribute',attribute_name='skin_local',port=1)
    x,y,z=[s.channel(m,'SeparateXYZ',p,port=k) for k in range(3)]
    a=s.mathnode(m,'ABSOLUTE',x)
    front=mul(mask(mad(y,-29.,-1.254)),mask(mad(a,-75.,6.11)))
    area=mul(front,mul(mask(mad(z,63.,-96.46)),mask(mad(z,-59.,98.176))))
    cells=s.noise(m,p,729.,2.9,.624,.221)
    pores=s.ramp(m,cells,[(.213,(.27,)*3),(.371,(.52,)*3),(.426,(.849,)*3),
                      (.498,(1.,)*3),(.612,(1.092,)*3),(.824,(.961,)*3)])
    marks=s.noise(m,s.vec(m,'MULTIPLY',p,(.71,1.,1.19)),214.,3.66,.607,.224)
    tone=s.ramp(m,marks,[(.277,(.562,.373,.269)),(.393,(.973,.816,.753)),
              (.493,(1.043,.986,.922)),(.576,(1.067,1.027,.968)),(.728,(.867,.789,.682))])
    tint=s.vec(m,'MULTIPLY',tone,pores)
    base=scale(old("Base Color"),tint,mul(area,.493))
    # 下唇の縁は髭の銀色を受けず、内側に向かって暗くなる。
    t=mask(mad(a,34.483,.0))
    vertical=mad(mul(t,t),.0057,mad(z,1.,-1.5052))
    lip=mul(mul(mask(mad(a,-112.,3.906)),mask(mad(y,-91.,-10.426))),
            mul(mask(mad(vertical,511.,3.81)),mask(mad(vertical,-789.,.127))))
    color=s.ramp(m,marks,[(.26,(.154,.042,.026)),(.51,(.204,.067,.052)),(.731,(.252,.093,.081))])
    base=s.channel(m,'MixRGB',mul(lip,.612),base,color)
    s.feed(m,bs,'Base Color',base)
    grain=mad(cells,.462,mad(marks,.761,-.648))
    rough=mad(mul(area,grain),.514,old('Roughness'))
    s.feed(m,bs,'Roughness',s.mathnode(m,'MINIMUM',.936,s.mathnode(m,'MAXIMUM',.318,rough)))
    bump=s.node(m,'Bump')
    s.feed(m,bump,'Normal',old('Normal'))
    s.feed(m,bump,'Distance',.000371)
    s.feed(m,bump,'Height',mad(pores,.77,mul(marks,.38)))
    s.feed(m,bump,'Strength',mul(area,.406))
    s.feed(m,bs,'Normal',bump.outputs[0])


class Glints:
    """角膜に写る小さな窓の光と眉下の返り。瞬きで受光面が隠れる。"""
    def __init__(self,actor):
        soften_ear(actor)
        complexion(actor)
        self.lines=[]
        objs=[o for o in actor.face.root.children if o.name.startswith('Sclera')]
        for eye in actor.face.eyes:
            open_lids(eye)
            ob=min(objs,key=lambda o:abs(o.data.vertices[36].co.x-eye.center.x))
            m=ob.data.materials[0]
            bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            pigment=bs.inputs["Base Color"].links[0].from_socket
            margin=s.channel(m,'Attribute',attribute_name='margin',port=2)
            p=s.node(m,'TexCoord',object=eye.pupil).outputs['Object']
            def point(cx,cz,w,h):
                q=s.vec(m,'SUBTRACT',p,(cx,0.,cz))
                q=s.vec(m,'MULTIPLY',q,(1./w,0.,1./h))
                rr=s.channel(m,'VectorMath',q,q,operation='DOT_PRODUCT',port=1)
                return s.mathnode(m,'EXPONENT',s.mathnode(m,'MULTIPLY',rr,-1.))
            # 真横から見た虹彩の楕円は残し、瞼の影と角膜の反射で黒い瞳孔を分ける。
            xy=s.vec(m,'MULTIPLY',p,(111.,0.,111.))
            r=s.channel(m,'VectorMath',xy,operation='LENGTH',port=1)
            radial=s.ramp(m,r,[(0.,(.108,)*3),(.29,(.16,)*3),(.391,(.83,)*3),
                               (.508,(1.106,.909,.722)),(.637,(.642,.547,.443)),
                               (.7,(1.,.92,.91)),(.974,(.753,.526,.485))])
            edge=s.mathnode(m,'MULTIPLY_ADD',margin,.736,.432)
            grain=s.noise(m,p,1393.,2.18,.57,.152)
            tint=s.mathnode(m,'MULTIPLY',edge,s.mathnode(m,'MULTIPLY_ADD',grain,1.051,.485))
            base=s.vec(m,'MULTIPLY',s.vec(m,'MULTIPLY',pigment,radial),tint)
            s.feed(m,bs,'Base Color',base)
            s.feed(m,bs,'Specular IOR Level',.154)
            s.feed(m,bs,'Coat Weight',.137)
            # 小さな月像は右上に残す。白目の中央や瞳孔全体を明るくしない。
            a=point(-.00348,.00242,.000783,.000364)
            b=point(-.00354,.00244,.00176,.000962)
            arc=s.mathnode(m,'MULTIPLY_ADD',a,3.733,s.mathnode(m,'MULTIPLY',b,.286))
            # 接眼側へカメラが回ると、月像と反対側の縁に窓の二次反射が残る。
            rim=point(.0037,.00061,.00124,.00058)
            value=s.mathnode(m,'MULTIPLY',s.mathnode(m,'MULTIPLY_ADD',rim,.884,arc),margin)
            reflected=s.vec(m,'MULTIPLY',(.727,.893,1.),value)
            rgb=s.vec(m,'ADD',reflected,s.vec(m,'MULTIPLY',base,(.298,)*3))
            s.feed(m,bs,'Emission Color',rgb)
            energy=bs.inputs['Emission Strength']
            self.lines.append((eye.side,energy))
        # 柔らかい月光をこめかみから頬へ。金具や手の端には当てない。
        field=bpy.data.collections.new("Casement • observer")
        for item in [actor.body,*actor.face.root.children]:
            if item.type=='MESH':field.objects.link(item)
        bounce=s.light("Moon • temple","AREA",(.679,.814,1.),4.22,
            (3.026,.664,2.214),(2.16,-.10,1.44),(.62,.884))
        bounce.light_linking.receiver_collection=field

    def key(self,g,blink,wonder):
        for side,energy in self.lines:
            energy.default_value=(.318+1.145*wonder)*smooth(.598,.04,blink[side])
            s.key(energy,g,"default_value")
