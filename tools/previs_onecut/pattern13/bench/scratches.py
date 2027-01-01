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
    x=-.0189+.0142*t
    z=.0126+.00619*t+.00164*math.sin(t*3.14159)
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
        self.source=reflected(1819.)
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
        for j in range(42):
            t=j/41.
            centre=location(t)
            half=.000317*math.sin(math.pi*t)**.42
            for k in (-1.,1.):
                p=centre+Vector((-.44*half*k,-.00001,half*k))
                vertices.append(p)
            if j:
                a=2*j
                faces.append((a-2,a,a+1,a-1))
        streak=c.mesh("Fine score • crown",vertices,faces,m,root,smooth=True)
        streak.visible_shadow=False
        streak.visible_diffuse=False
        streak.visible_glossy=False
        streak.visible_transmission=False
        self.pose(1711)

    def pose(self,g):
        check=ease(1793.,1809.,g)-ease(1827.,1847.,g)
        if check>0.:
            angle=self.source.angle(reflected(g))
            self.flare.default_value=check*(.136+5.41*math.exp(-((angle/.143)**2)))
        else:
            self.flare.default_value=.0
