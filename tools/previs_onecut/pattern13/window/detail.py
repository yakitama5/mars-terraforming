"""光軸と横顔が同時に映る時の眼と、袖を通る腕。"""
from math import exp
import bpy
import numpy as np
import stage as s
from people.elder import smooth_vec
from clock9 import smooth


def crease_robe(actor):
    """骨に追従する羊毛の袖。折り返しの分量と肘へ向かう寄せじわを変える。"""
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
        pressure=.0036*np.cos(87.*z+slope+1.14*band)*(.76+.416*np.cos(3.*a-.873))
        pull=(pressure+.00344*band+.0012*np.sin(11.*a+8.*z)-.0076*edge)*t
        shift=.00439*edge*t*(np.sin(3.*a+phase)+.437*np.sin(5.*a))
        pos+=(pull/np.maximum(r,.001))[:,None]*(d-z[:,None]*np.asarray(shaft,'f'))
        pos+=shift[:,None]*np.asarray(shaft,'f')
    body.vertices.foreach_set("co",pos.ravel())
    body.update()


def open_lids(eye):
    """驚きの山に合わせて瞼を開く。角膜の縁と両瞼は同じ量だけ送る。"""
    for k,(close,wide) in enumerate(eye.keys):
        for i,vertex in enumerate(wide.data):
            v,u=divmod(i,73)
            t=max(0.,1.-((u-36.)/36.)**2)
            if k==0:
                dz=(-.00035+.00148*v/18.)
                vertex.co.y-=.00071*t
            else:
                q=v if k==1 else 13-v
                dz=(.00113 if k==1 else -.00035)*exp(-.033*q*q)
                vertex.co.y-=.00076*t*exp(-.058*q*q)
            vertex.co.z+=dz*t**.752


class Glints:
    """角膜に写る小さな窓の光と眉下の返り。瞬きで受光面が隠れる。"""
    def __init__(self,actor):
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
            # 瞳孔から外側へずらした縦長の窓と、角膜周縁の柔らかなにじみ。
            a=point(-.00335,.000692,.00078,.00107)
            b=point(-.00366,.00088,.00213,.00184)
            arc=s.mathnode(m,'MULTIPLY_ADD',a,1.617,s.mathnode(m,'MULTIPLY',b,.132))
            value=s.mathnode(m,'MULTIPLY',arc,margin)
            reflected=s.vec(m,'MULTIPLY',(.601,.81,1.),value)
            rgb=s.vec(m,'ADD',reflected,s.vec(m,'MULTIPLY',pigment,(.29,)*3))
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
            energy.default_value=(.203+.684*wonder)*smooth(.598,.04,blink[side])
            s.key(energy,g,"default_value")
