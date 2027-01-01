"""検品で斜光が走る、研磨途中の細い摺り目。"""
import math

import bpy
from mathutils import Vector
from clock9 import ease
import craft as c
import stage as s

from bench.glass import half_sag
from bench.action import holding
from bench.look import framing


def location(t=.5):
    x=-.0187+.0168*t
    z=.0002-.0093*t+.00123*math.sin(t*3.14159)
    return Vector((x,-half_sag(math.hypot(x,z))-.000123,z))


def reflected(g):
    p,r=holding(g)
    eye=framing(g)[0]
    scratch=location()
    normal=Vector((scratch.x,-math.sqrt(.193**2-scratch.x**2-scratch.z**2),scratch.z)).normalized()
    n=r.to_matrix()@normal
    beam=(p+r.to_matrix()@scratch-eye).normalized()
    return beam.reflect(n)


class Scratch:
    def __init__(self,root):
        self.source=reflected(1821.)
        m=bpy.data.materials.new("Inspection • residual stria")
        m.use_nodes=True
        m.cycles.emission_sampling='NONE'
        m.node_tree.nodes.clear()
        clear=s.channel(m,'BsdfTransparent',(.978,.986,.97,1.))
        shine=s.node(m,'Emission')
        s.feed(m,shine,"Color",(1.,.911,.779,1.))
        self.flare=shine.inputs["Strength"]
        finish=s.channel(m,'AddShader',clear,shine.outputs[0])
        s.feed(m,s.node(m,'OutputMaterial'),'Surface',finish)
        vertices,faces=[],[]
        # 一粒だけの深い線の両側に、研磨材が引いたごく短い筋を残す。
        for strand,lo,hi,offset,width in ((0,.0,1.,0.,.000206),
                                         (1,.073,.695,.00245,.000111),
                                         (2,.241,.942,-.00239,.000069),
                                         (3,.392,.527,-.0041,.000057)):
            for j in range(42):
                u=j/41.
                t=lo+(hi-lo)*u
                centre=location(t)
                half=width*math.sin(math.pi*u)**.48*(.809+.254*math.sin(28.*u+strand)+.161*math.cos(15.*u))
                drift=offset*(.83+.327*u+.043*math.sin(t*19.))
                for k in (-1.,1.):
                    p=centre+Vector((.71*(drift+half*k),.0,.79*(drift+half*k)))
                    p.y=-half_sag(math.hypot(p.x,p.z))-.000123
                    vertices.append(p)
                if j:
                    a=len(vertices)-2
                    faces.append((a-2,a,a+1,a-1))
        streak=c.mesh("Fine score • crown",vertices,faces,m,root,smooth=True)
        streak.visible_shadow=False
        streak.visible_diffuse=False
        streak.visible_glossy=False
        streak.visible_transmission=False
        self.pose(1711)

    def pose(self,g):
        check=ease(1805.,1817.,g)-ease(1833.,1844.,g)
        if check>0.:
            angle=self.source.angle(reflected(g))
            self.flare.default_value=check*(.541+4.324*math.exp(-((angle/.114)**2)))
        else:
            self.flare.default_value=.848*(ease(1855.,1859.,g)-ease(1859.,1864.,g))
