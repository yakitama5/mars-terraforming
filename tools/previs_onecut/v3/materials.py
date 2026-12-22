"""Cyclesノードを、値または既存出力から組み立てる。"""
import bpy
from numbers import Real


def connect(tree,dst,value):
    if hasattr(value,'is_output'):
        tree.links.new(value,dst)
    elif isinstance(value,Real) and dst.type=='RGBA':
        dst.default_value=(value,value,value,1)
    elif isinstance(value,Real) and dst.type=='VECTOR':
        dst.default_value=(value,)*3
    elif dst.type=='RGBA' and len(value)==3:
        dst.default_value=(*value,1)
    else:
        dst.default_value=value


class Shader:
    def __init__(self,tree):
        self.tree=tree

    def node(self,kind,*values,**props):
        n=self.tree.nodes.new('ShaderNode'+kind)
        for name,v in props.items():
            setattr(n,name,v)
        for socket,v in zip(n.inputs,values):
            if v is not None:
                connect(self.tree,socket,v)
        return n

    def set(self,n,**values):
        for key,value in values.items():
            connect(self.tree,n.inputs[key.replace('_',' ')],value)
        return n

    def out(self,n,key,v):
        connect(self.tree,n.inputs[key],v)

    def calc(self,op,*args):
        return self.node('Math',*args,operation=op).outputs[0]

    def add(self,a,b):
        return self.calc('ADD',a,b)

    def mul(self,a,b):
        return self.calc('MULTIPLY',a,b)

    def vec(self,op,a,b):
        n=self.node('VectorMath',operation=op)
        self.out(n,0,a)
        self.out(n,'Scale' if op=='SCALE' else 1,b)
        return n.outputs['Value' if op in ('DOT_PRODUCT','DISTANCE') else 'Vector']

    def mix(self,t,a,b,op='MIX'):
        return self.node('MixRGB',t,a,b,blend_type=op).outputs[0]

    def plus(self,a,b):
        return self.vec('ADD',a,b)

    def scale(self,a,t):
        return self.vec('SCALE',a,t)

    def range(self,v,a,b,low=0.,high=1.):
        return self.node('MapRange',v,a,b,low,high,interpolation_type='SMOOTHERSTEP',clamp=True).outputs['Result']

    def noise(self,p,scale,detail=5,roughness=.62,stretch=0.):
        n=self.node('TexNoise')
        self.set(n,Vector=p,Scale=scale,Detail=detail,Roughness=roughness,Distortion=stretch)
        return n.outputs['Fac']

    def value(self,name,v):
        e=self.node('Value',label=name)
        e.outputs[0].default_value=v
        return e.outputs[0]


def material(name):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.cycles.emission_sampling='NONE'
    m.node_tree.nodes.clear()
    shader=Shader(m.node_tree)
    return m,shader,shader.node('OutputMaterial')
