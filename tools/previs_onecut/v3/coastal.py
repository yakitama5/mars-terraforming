"""ケープの斜光、海岸、支持金具。二つのシーンで同じ物理配置を参照する。"""
from math import cos,sin,radians
import hashlib
import numpy as np
import bpy
from mathutils import Vector
from materials import Shader
from projection import FOOT,ORBIT,DECK
from workshop import group
import launch_bank as bank
import skin_metal
import mobile
import ocean_edge
from swell import SEED,seconds,spectrum


def rotate_sky(world):
    tree=world.node_tree
    shader=Shader(tree)
    output=next(n for n in tree.nodes if n.type=='OUTPUT_WORLD')
    master=output.inputs['Surface'].links[0].from_node
    if master.type=='MIX_SHADER':
        # 旧版夜空をバイパスし、朝の環境マップだけを使う。
        shader.out(output,'Surface',master.inputs[2].links[0].from_socket)
    for tex in list(tree.nodes):
        if tex.type!='TEX_COORD':
            continue
        v=tex.outputs['Generated']
        prior=[link.to_socket for link in v.links]
        if prior:
            spin=shader.node('VectorRotate',rotation_type='AXIS_ANGLE')
            shader.set(spin,Vector=v,Axis=(0.,0.,1.),Angle=radians(16.))
            for destination in prior:
                tree.links.new(spin.outputs['Vector'],destination)


def anchor(mat,root):
    if not mat or not mat.node_tree:
        return
    s=Shader(mat.node_tree)
    links=[x for x in s.tree.links if x.from_node.type=='NEW_GEOMETRY' and x.from_socket.name=='Position']
    if not links:
        return
    position=s.plus(s.node('TexCoord',object=root).outputs['Object'],tuple(DECK))
    for link in links:
        s.tree.links.new(position,link.to_socket)


def lights(sc,origin):
    for o in [x for x in sc.objects if x.name.startswith('Pad_Sun_')]:
        o.parent=origin
        o.location-=DECK
        if o.name.endswith('SunriseKey'):
            o.data.energy=8.07
            o.rotation_mode='QUATERNION'
            o.rotation_quaternion=Vector((.801,-.525,-.294)).to_track_quat('-Z','Y')
            o.data.color=(1.,.657,.362)
            o.data.angle=radians(1.22)
        elif o.name.endswith('WarmBounce'):
            o.data.energy=.18
        else:
            o.data.energy=.383


class Channel:
    def __init__(self,sc):
        o=self.sea=sc.objects['Pad_MorningSea']
        self.base,fade,self.sag=ocean_edge.extend(o)
        self.mesh=o.data
        self.wave=self.base.copy()
        x,y,z=self.base.T
        self.waves=[]
        for k,w,h,a,b,p in list(spectrum())[:12]:
            t=k*(x*a+y*b)*.39+p
            self.waves.append((w,h*np.cos(t)*fade,h*np.sin(t)*fade))
        self.update(690)

    def update(self,n):
        t=seconds(n+420)
        z=self.wave[:,2]
        z[:]=self.base[:,2]*.61
        for w,c,s in self.waves:
            z+=.57*(cos(w*t)*c+sin(w*t)*s)
        z+=self.sag
        self.mesh.vertices.foreach_set('co',self.wave.ravel())
        self.mesh.update()
        near=z[:ocean_edge.INNER]
        return dict(seed=SEED,seconds=t,crests=[float(near.min()),float(near.max())],
                    near_sha256=hashlib.sha256(self.wave[:ocean_edge.INNER].tobytes()).hexdigest(),
                    ocean_radius=ocean_edge.RADIUS,coverage_m=ocean_edge.LIMIT,
                    surface_sha256=hashlib.sha256(self.wave.tobytes()).hexdigest(),
                    crest_probes=z[::3678].tolist())

    def skyline(self,pad,cam):
        m=pad.matrix_world.inverted()@cam.matrix_world
        view=m.to_quaternion().to_matrix().to_4x4()
        view.translation=m.translation
        return ocean_edge.audit(np.asarray(view,float),cam.data.lens,self.wave,
                                cam.data.clip_end,pad.matrix_world.to_scale().x)


FILES=['coastal.py','ocean_edge.py','launch_bank.py','skin_metal.py','materials.py','swell.py','mobile.py','rollmark.py',
       'workshop.py','projection.py','flight.py','camera_path.py']


def altitude(obj,reference):
    """原点やバウンドの表示値でなく、締結後の頂点を同じ座標で比べる。"""
    m=reference.inverted()@obj.matrix_world
    data=obj.data
    v=np.empty((len(data.vertices),3),'f')
    data.vertices.foreach_get('co',v.ravel())
    z=v@np.array(m[2][:3],float)+m[2][3]
    return [round(float(z.min()),5),round(float(z.max()),5)]


class Cape:
    def __init__(self,sc):
        self.sc=sc
        members,self.sky,self.signature=bank.append(sc)
        self.inputs=[bank.BANK,bank.MANIFEST,bank.SOURCE,*(bank.source(k) for k in bank.ASSETS)]
        self.root=pad=sc.objects[bank.PAD]
        self.hero=hero=sc.objects[bank.HERO]
        self.stages=[sc.objects[f'Saturn stage {i}'] for i in range(1,4)]
        self.ports=[sc.objects['F1 port '+str(i)] for i in range(5)]
        self.panels=[sc.objects[f'Section {i} {side}'] for i in range(1,4) for side in (-1,1)]
        self.surface=[x for x in hero.children_recursive if x.type=='MESH']
        pad.rotation_mode='QUATERNION'
        pad.rotation_quaternion=ORBIT
        pad.location=FOOT
        pad.scale=(1.,)*3
        lights(sc,pad)
        rotate_sky(self.sky)
        self.channel=Channel(sc)
        bpy.context.view_layer.update()
        members.extend(mobile.detail(sc,pad))
        part={hero,*hero.children_recursive}
        ground=set(members)-part-{pad}
        for mat in {m.material for o in ground for m in o.material_slots}:
            anchor(mat,pad)
        scatter(sc,pad,ground)
        skin_metal.finish(sc)
        self.adapter=mobile.fairing(sc,hero)
        bpy.context.view_layer.update()
        self.audit=self.gaps()
        self.sockets={o.name:[list(row) for row in pad.matrix_world.inverted()@o.matrix_world]
            for o in [hero,*self.stages,*self.ports,*self.panels,
               *(x for x in ground if x.name.startswith(('Clamp hinge','Swing arm ','Pad_Sun_',
                  'pad_shoe ','floodlight ','S04_Red_LUT_Tower')))]}
        self.vehicle=group(sc,'Apollo flight hardware',part)
        self.coast=group(sc,'Atlantic launch site',ground)
        self.collections=[self.vehicle,self.coast]

    def gaps(self,deps=None):
        def current(obj):
            return obj.evaluated_get(deps) if deps is not None else obj
        ranges={}
        reference=current(self.hero).matrix_world
        for o in self.surface:
            if o in self.panels or o.name.startswith(('Inconel wall','Service module adapter')):
                ranges[o.name]=altitude(current(o),reference)
            if o.parent.name.startswith('p1_'):
                ranges[o.parent.name]=altitude(current(o),reference)
        offsets={o.name:round(1000.*current(o).matrix_basis.translation.length,6)
                 for o in self.stages+self.panels}
        if max(offsets.values())>.01:
            raise ValueError(('段間または半殻に隙間',offsets))
        edges=[]
        for side in (-1,1):
            course=['Inconel wall',f'Section 1 {side}','p1_02_interstage_s1_s2_fix',
                    f'Section 2 {side}','p1_03_interstage_s2_s4b_fix',f'Section 3 {side}']
            edges.extend(round(ranges[b][0]-ranges[a][1],6) for a,b in zip(course,course[1:]))
        if max(edges)>.001 or abs(ranges['Section 3 1'][1]-110.54)>.001:
            raise ValueError(('段間',edges,ranges))
        return dict(axial_bounds_m=ranges,joints_m=edges,maximum_gap_mm=round(1000*max(0.,*edges),4),
                    origin_residual_mm=offsets,service_radius=self.adapter)

    def state(self,n):
        bracket=[self.channel.update(k) for k in (n-1,n,n+1)]
        return dict(frame=n,sea=self.channel.update(n),sky=self.sky.name,origin=list(FOOT),
                    orientation=list(ORBIT),assets=self.signature['inputs'],assembly=self.audit,
                    sea_bracket=bracket,moored_local=self.sockets,
                    closed=True,linear_m_s=[0.,0.,0.],angular_rad_s=[0.,0.,0.],
                    sources={o.name:[o.data.energy,*o.data.color,o.data.angle]
                             for o in self.coast.objects if o.type=='LIGHT' and o.data.type=='SUN'})

    def verify_latched(self,dg):
        pad=self.root.evaluated_get(dg).matrix_world
        inverse=pad.inverted()
        errors=[]
        for name,expected in self.sockets.items():
            pose=inverse@self.sc.objects[name].evaluated_get(dg).matrix_world
            diff=np.asarray(pose)-np.asarray(expected)
            errors.append((float(np.linalg.norm(diff[:3,3]))*1000.,name,'mm'))
            errors.append((float(np.abs(diff[:3,:3]).max())*1000.,name,'matrix_milli'))
        peak,part,unit=max(errors)
        if peak>1.:
            raise ValueError(('設備の接続位置',peak,part,unit))
        return dict(tested=len(self.sockets),peak=peak,part=part,unit=unit)



def scatter(sc,pad,objects):
    """海上の塩霧。遠ざかるほど朝の直射方向の色へ。発射台周辺ではゼロ。"""
    materials={slot.material for obj in objects
               if obj.name.startswith(('Pad_MorningSea','Pad_Coastal','Pad_VAB','Pad_Telemetry',
                                       'S04_Coastal','Pad_GrassField','Pad_AccessRoad'))
               for slot in obj.material_slots}
    for m in materials:
        if not m or not m.node_tree:
            continue
        s=Shader(m.node_tree)
        dst=next((n for n in s.tree.nodes if n.type=='OUTPUT_MATERIAL'),None)
        if dst is None or not dst.inputs['Surface'].is_linked:
            continue
        front=dst.inputs['Surface'].links[0].from_socket
        pos=s.node('TexCoord',object=pad).outputs['Object']
        d=s.vec('DISTANCE',pos,(0.,-96.,26.))
        drift=s.noise(s.vec('MULTIPLY',pos,(.002,.006,.012)),1.,5,.62)
        warm=s.vec('DOT_PRODUCT',s.node('NewGeometry').outputs['Incoming'],tuple(ORBIT@Vector((1.,0.,0.))))
        sun=s.range(warm,-.41,.56)
        color=s.mix(sun,(.524,.526,.587),(1.645,1.101,.589))
        mist=s.node('Emission',color,s.range(drift,.25,.75,.8,1.)).outputs[0]
        clear=s.calc('MAXIMUM',s.calc('SUBTRACT',d,203.),0.)
        density=s.add(.00035,s.mul(.000214,drift))
        depth=s.calc('EXPONENT',s.mul(-1.,s.mul(clear,density)))
        trans=s.mul(s.node('LightPath').outputs['Is Camera Ray'],s.calc('SUBTRACT',1.,depth))
        s.out(dst,'Surface',s.node('MixShader',trans,front,mist).outputs[0])
    sea=sc.objects['Pad_MorningSea'].active_material
    s=Shader(sea.node_tree)
    # 遠い海の塩霧を透過して同じ方向の実際の空を見る。人工の空色を
    # 引き伸ばさず、カメラが回っても太陽側だけの散乱が同じ位置に残る。
    output=next(n for n in s.tree.nodes if n.type=='OUTPUT_MATERIAL')
    surface=output.inputs['Surface'].links[0].from_socket
    loc=s.node('TexCoord',object=pad).outputs['Object']
    dist=s.vec('DISTANCE',loc,(0.,0.,-20.))
    clear=s.range(dist,11200.,44800.)
    away=s.node('NewGeometry').outputs['Backfacing']
    opacity=s.mul(s.node('LightPath').outputs['Is Camera Ray'],s.calc('MAXIMUM',clear,away))
    fog=s.node('MixShader',opacity,surface,s.node('BsdfTransparent').outputs[0])
    s.out(output,'Surface',fog.outputs[0])
    # 近くの海面は微細な反射と沖合のうねり、海岸では元の測深マスクを維持。
    for n in list(s.tree.nodes):
        if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked:
            albedo=n.inputs['Base Color'].links[0].from_socket
            s.set(n,IOR=1.333,Roughness=.295,
                  Base_Color=s.vec('MULTIPLY',albedo,(1.18,1.18,.597)))
        if n.type=='BSDF_GLOSSY':
            v=s.node('TexCoord').outputs['Object']
            offset=s.vec('MULTIPLY',v,(.563,2.676,1.))
            h=s.noise(offset,.173,6,.622,.728)
            q=s.noise(v,1.8,3,.738)
            bump=s.node('Bump')
            s.set(bump,Height=s.add(h,s.mul(.27,q)),Strength=.38,Distance=.164,
                  Normal=n.inputs['Normal'].links[0].from_socket)
            s.set(n,Normal=bump.outputs[0],Roughness=s.range(q,.24,.71,.095,.266))

