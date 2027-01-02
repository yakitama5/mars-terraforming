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
    x=-.0214+.0188*t
    z=-.0107-.0093*t+.00169*math.sin(t*3.14159)+.00042*math.sin(t*8.24)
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
        s.feed(m,shine,"Color",(1.,.879,.706,1.))
        self.flare=shine.inputs["Strength"]
        finish=s.channel(m,'AddShader',clear,shine.outputs[0])
        s.feed(m,s.node(m,'OutputMaterial'),'Surface',finish)
        vertices,faces=[],[]
        # 研磨面の同じ向きに残る細い筋。太さと始端をずらしても枝分かれはさせない。
        for strand,lo,hi,offset,width in ((0,.0,1.,0.,.000189),
                                         (1,.127,.863,.00348,.000101),
                                         (2,.286,.947,-.00315,.000071)):
            for j in range(42):
                u=j/41.
                t=lo+(hi-lo)*u
                centre=location(t)
                half=width*math.sin(math.pi*u)**.62*(.983+.086*math.sin(21.*u+strand))
                drift=offset*(.991+.047*math.sin(t*3.6)+.015*math.sin(t*12.1))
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
        check=ease(1801.,1815.,g)-ease(1837.,1849.,g)
        if check>0.:
            angle=self.source.angle(reflected(g))
            self.flare.default_value=check*(.617+2.78*math.exp(-((angle/.192)**2)))
        else:
            self.flare.default_value=.848*(ease(1855.,1859.,g)-ease(1859.,1864.,g))
