"""風の中の穂先から、槍の先に見える巨象へ。"""
import math
import bpy
import numpy as np
import shot_path as old
from mathutils import Vector
from timing import TPS, DRAW, SWING, RELEASE

# 走者B基準。最後はv4の実曲線に接続するため補間の前後点も残す。
FOLLOW = np.array([
    (583, 3.05,-1.32,1.18,-62,5,19,3.26,7.7),
    (592, 2.01,-1.15,1.24,-47,5,22,2.58,7.8),
    (TPS, 1.56,-.67,.99,-40,8,24.4,1.54,8.4),
    (639, 1.53,-.62,.965,-40,8.6,24.8,1.52,8.6),
    (DRAW, 1.56,-.64,.985,-40,8.3,24.9,1.55,8.8),
    (698,1.68,-1.19,1.31,-35,4,25.1,1.97,9.1),
    (SWING,1.91,-1.7,1.48,-33,1.5,25.2,2.42,9.3),
    (RELEASE,2.74,-1.93,1.41,-41,.2,24.9,3.3,9.4),
    (724,3.95,-1.88,1.56,-53,-1,24,4.68,9.5),
    *old.CHASE[-5:]])
MACRO = old.PathCurve(np.array([
    (370,-.45,-.79,1.55,4,-5,26,2.1,5.8),
    (399,-.227,-.682,.77,1,-9,32,.74,4.7),
    (433,-.139,-.610,.622,-.9,-1.3,42,.635,4.8),
    (451,-.116,-.584,.596,-2,.75,44,.613,4.6),
    (472,-.089,-.557,.584,-4,1.8,42,.572,4.8),
    (494,-.069,-.545,.57,-4.5,.6,34,.55,5.2),
    (516,.004,-.562,.59,10.3,-4.8,21.4,1.26,10),
    (530,-.05,-.55,.54,14,-5,20,1.16,11)]))


class Lens(old.PathCurve):
    def __init__(self, data):
        self.chasing = data is old.CHASE
        super().__init__(FOLLOW if self.chasing else data)

    def __call__(self, f):
        base = super().__call__(f)
        if not self.chasing and 498 < f < 561:
            rise = old.curve(f,498,37)*(1-old.curve(f,545.25,15.75))
            base[2] += .116*rise
            base[4] -= 5.1*rise
        if self.chasing or not 370.5 < f < 530:
            return base
        w = old.curve(f,370.5,32)*(1-old.curve(f,485,45))
        values=base+w*(MACRO(f)-base)
        lock=old.curve(f,401,26)*(1-old.curve(f,475,28))
        # カメラを左へ回り込み、木の右側の抜けに揺れる籾を置く。
        values[0]+=lock*(-.253-values[0]+.0011*(f-451))
        values[3]+=lock*(6.8-values[3])
        values[7]+=lock*(6.3-values[7])
        x,y,z,az,el=values[:5]
        eye=np.array(old.point(x,y,z))
        a,b=map(math.radians,(az,el))
        gaze=(np.array(old.D)*math.cos(a)+np.array(old.R)*math.sin(a))*math.cos(b)
        gaze[2]=math.sin(b)
        # 軸先端の小穂のうち手前に出た実の表面を追う。
        p=KERNELS.copy()
        p[:,:2]+=(p[:,2:]/.62)**2*offset(f)
        depth=np.quantile((p+ROOT-eye)@gaze,.22)
        values[6]+=lock*(depth-values[6])
        return values


def seed(sc):
    # 穂軸と小穂を円断面で組み、芒の太さ・長さ・色にばらつきを付ける。

    mesh = bpy.data.meshes.new('Wild oat')
    obj = bpy.data.objects.new(mesh.name, mesh)
    sc.collection.objects.link(obj)
    for collection in (bpy.data.collections['Seed heads • side light receivers'],
                       bpy.data.collections['Valley floor • early sun receivers']):
        if obj.name not in collection.objects:
            collection.objects.link(obj)
    receivers=bpy.data.collections.new('Sunlit awns')
    receivers.objects.link(obj)
    sun=bpy.data.lights.new('Late sun through oats','SUN')
    sun.color=(1.,.86,.61)
    sun.angle=math.radians(7)
    rim=bpy.data.objects.new(sun.name,sun)
    sc.collection.objects.link(rim)
    rim.light_linking.receiver_collection=receivers
    rim.visible_volume_scatter=False
    rim.rotation_euler=Vector((.87,.34,.39)).to_track_quat('Z','Y').to_euler()
    for f,ev in [(370,0.),(411,7.7),(483,7.7),(523,0.)]:
        sun.energy=ev
        sun.keyframe_insert('energy',frame=f)
    # 芒は透ける薄い繊維。籾の稜と腹には別々のざらつきと濃淡を付ける。
    for name,color,rough,transmission in (
        ('Rachis',(.31,.132,.034,1),.59,.12),
        ('Husk',(.61,.35,.097,1),.47,.18),
        ('Awn',(.93,.74,.34,1),.37,.46),
        ('Kernel',(.39,.187,.042,1),.53,.11),
        ('Glume',(.79,.53,.22,1),.43,.23)):
        grain=bpy.data.materials.new('Oat '+name)
        grain.use_nodes=True
        nodes,links=grain.node_tree.nodes,grain.node_tree.links
        shell=nodes.get('Principled BSDF')
        shell.inputs['Base Color'].default_value=color
        shell.inputs['Roughness'].default_value=rough
        shell.inputs['Sheen Weight'].default_value=.16
        sheen=nodes.new('ShaderNodeBsdfTranslucent')
        sheen.inputs[0].default_value=color
        mix=nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=transmission
        links.new(shell.outputs[0],mix.inputs[1])
        links.new(sheen.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],nodes.get('Material Output').inputs[0])
        mesh.materials.append(grain)
    xyz,faces,slot=GEOMETRY
    mesh.from_pydata(xyz,[],faces)
    mesh.polygons.foreach_set('material_index',np.array(slot,'i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(slot),bool))
    mesh.update()
    obj.location=ROOT
    obj.shape_key_add(name='Root')
    for i,amplitude in enumerate(AMPLITUDE):
        k=obj.shape_key_add(name=f'Wind {i}')
        p=np.array(xyz)
        p[:,i]+=amplitude*(p[:,2]/.62)**2
        k.data.foreach_set('co',p.astype('f').ravel())
        k.slider_min=-1
        for n in range(350*8,601*8):
            f=n/8
            k.value=offset(f)[i]/amplitude
            k.keyframe_insert('value',frame=f)
    # 前後は草の中に収め、風の変形と分離する。
    for f,s in [(370,.001),(395,1),(553,1),(566,.001)]:
        obj.scale = (s,s,s)
        obj.keyframe_insert('scale',frame=f)
    return obj


def geometry():
    rng=np.random.default_rng(357)
    kernel=[]
    xyz, faces, slot = [], [], []

    def stem(path, widths, color, n=6):
        direction = (path[-1]-path[0]).normalized()
        x = direction.cross(Vector((0,1,0))).normalized()
        y = direction.cross(x)
        for j,(p,r) in enumerate(zip(path,widths)):
            k = len(xyz)
            for i in range(n):
                a = math.tau*i/n
                xyz.append(tuple(p+float(r)*(math.cos(a)*x+math.sin(a)*y)))
                if j:
                    h = (i+1)%n
                    faces.append((k+i-n,k+h-n,k+h,k+i))
                    slot.append(4 if n==9 and i in (1,5) else color)

    def axis(t):
        return Vector((.066*t*t-.018*t,.012*t,.634*t-.013*t*t))
    stem([axis(t) for t in np.linspace(0,1,48)],np.linspace(.0021,.00034,48),1)
    for j in range(49):
        q = j/49
        a = 2.4*j+rng.normal(0,.22)
        r = Vector((math.cos(a),math.sin(a),0))
        p = axis(.757+.243*q)
        v = r*rng.uniform(.007,.022)*(1-q**2)+Vector((.005,.001,.026))
        stem([p,p+v*.68,p+v],[.00045,.00034,.00025],0)
        for b in range(3):
            start = p+v*(.54+.2*b)
            s = r*.32+Vector((.25,-.18+.18*b,1))
            s *= rng.uniform(.009,.018)
            stem([start,start+s*.24,start+s*.52,start+s*.78,start+s],
                 [.00027,.00146,.0018,.00112,.00019],int(rng.choice([0,1,1,4,3])),9)
            if j>=40:kernel.extend(xyz[-36:-9])
            stem([start+s,start+s*rng.uniform(1.7,3.1)],
                 [.00033,.000065],2,5)
    return (xyz,faces,slot),np.asarray(kernel)


def offset(f):
    t=f-451
    return AMPLITUDE*np.array([-.72*math.cos(.101*t)+.23*math.cos(.19*t+.15),
                               .67*math.sin(.095*t+.47)+.26*math.cos(.137*t)])


AMPLITUDE=np.array([.027,.016])
ROOT=np.array(old.point(-.101,-.004,-.015))
GEOMETRY,KERNELS=geometry()
