"""紙面から一つの軸で起こす縦通材・外板・取付金具。"""
from math import pi,cos,sin,tan
import bpy
from mathutils import Quaternion
from camera_path import linear
from flight import curve,key
from materials import Shader,material
from projection import X,HEIGHT,rise,scale
from workshop import group,available,DAY_CUT
from mobile import articulation

STATIONS=(
    [(4.,6.62),(6.3,6.64),(11.,6.61),(16.,6.59),(22.,6.59),(29.,6.59),
     (35.,6.59),(40.85,6.6),(42.,6.59),(44.5,6.55),(47.,6.55)],
    [(47.,6.55),(49.,6.59),(54.,6.58),(60.,6.58),(67.,6.58),(73.6,6.58),
     (76.,6.55),(79.4,5.49),(82.8,4.46)],
    [(82.8,4.46),(85.,4.48),(87.6,4.48),(92.2,2.91),(96.6,2.91),
     (99.75,1.19),(101.,.71),(105.5,.46),(109.35,.46),(HEIGHT,.051)])
# カプセルから順に覆う。各段で左右の縁が軸に揃ってから次の継手へ。
CLOSURES=(629,609,586)


def scaffold(sc,hero,level):
    shape=STATIONS[level]
    prefix='Longerons '+str(level)
    data=bpy.data.curves.new(prefix,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=.083
    data.bevel_resolution=1
    data.resolution_u=1
    data.use_fill_caps=True
    def run(points,closed=False,thickness=1.):
        spline=data.splines.new('POLY')
        spline.points.add(len(points)-1)
        for p,v in zip(spline.points,points,strict=True):
            p.co=(*v,1)
            p.radius=thickness
        spline.use_cyclic_u=closed
    def polar(z,r,angle,dx=0.):
        return dx+r*cos(angle),r*sin(angle),z
    def hoop(z,r,dx=0.,thickness=1.):
        run([polar(z,r,j*pi/40,dx) for j in range(80)],True,thickness)
    for k,(z,r) in enumerate(shape):
        hoop(z,r,0.,1.143 if k==0 or k==len(shape)-1 else .86)
        if k==0 or k==len(shape)-1:
            hoop(z+(.521 if k==0 else -.521),r*.996,0.,.566)
    ribs=8 if level==2 else 12
    for k in range(ribs):
        a=k*2*pi/ribs
        run([polar(z,r,a) for z,r in shape],False,1.18 if k%(ribs//2)==0 else .751)
        for i,((z,r),(top,rr)) in enumerate(zip(shape,shape[1:])):
            if i==1 or (level==0 and i==6) or z in (76.,92.2,101.):
                angle=a+(1 if k%2 else -1)*2*pi/ribs
                run([polar(z,r,a),polar(top,rr,angle)],False,.64)
    if level==0:
        for dx in (-5.135,0.,5.135):
            for a in (0.,pi):
                run([(dx+2.408*cos(a),0.,.102),(dx+1.37*cos(a),0.,3.67),
                     (dx+1.33*cos(a),0.,4.12)],False,.94)
            run([(dx-2.408,0.,.102),(dx+2.408,0.,.102)],False,.94)
    shell=bpy.data.objects.new(prefix,data)
    sc.collection.objects.link(shell)
    shell.parent=hero
    m,s,end=material('Brass and ivory '+str(level))
    metal=s.node('BsdfPrincipled')
    s.set(metal,Base_Color=(.89,.577,.247),Roughness=.274,Metallic=.69,
          Emission_Color=(1.,.651,.332),Emission_Strength=1.16)
    s.out(end,'Surface',metal.outputs[0])
    data.materials.append(m)
    # 先にインク面から厚みを生じ、その後に直立。縦ロッドは常に紙より上。
    shut=CLOSURES[level]
    for f in range(510,shut+33):
        a=pi*.5*rise(f)
        d=.001+.999*curve(f,539.,26.)
        d=min(d,.001+.432*tan(a))
        key(shell,f,scale=(1,d,1))
        strength=curve(f,510.,14.)*(1.-curve(f,shut+8,20))
        data.bevel_depth=.0002+strength*.107
        data.keyframe_insert('bevel_depth',frame=f)
    linear(shell)
    linear(data)
    return shell


def plate_stroke(o,start):
    """半殻の局所Zで溶接位置を動かす。閉じる前の未加工部分は影も出さない。"""
    level=int(o.name.split()[1])-1
    zmin,zmax=STATIONS[level][0][0],STATIONS[level][-1][0]
    for slot in o.material_slots:
        m=slot.material.copy()
        slot.link='OBJECT'
        slot.material=m
        s=Shader(m.node_tree)
        out=next(n for n in s.tree.nodes if n.type=='OUTPUT_MATERIAL')
        surface=out.inputs['Surface'].links[0].from_socket
        co=s.node('TexCoord').outputs['Object']
        z=s.node('SeparateXYZ',co).outputs[2]
        front=s.value('Joint height',zmax+3.)
        for frame in range(start-2,start+21):
            front.default_value=zmax+3.-(zmax-zmin+7.)*curve(frame,start,19.)
            front.keyframe_insert('default_value',frame=frame)
        linear(m.node_tree)
        noise=s.noise(co,1.12,4,.67)
        profile=s.add(z,s.mul(.91,noise))
        bounds=s.calc('SUBTRACT',profile,front)
        visible=s.range(bounds,-.14,.07)
        glow=s.range(bounds,-.1,1.15,1.,0.)
        shade=s.node('Emission',(1.,.416,.125),s.mul(glow,3.92))
        both=s.node('AddShader',surface,shade.outputs[0])
        film=s.node('MixShader',visible,s.node('BsdfTransparent').outputs[0],both.outputs[0])
        s.out(out,'Surface',film.outputs[0])


def hardware(obj):
    if obj.name.startswith('Section '):
        _,i,side=obj.name.split()
        level=int(i)-1
        start=CLOSURES[int(i)-1]+(0 if side=='1' else 3)
        side=float(side)
        plate_stroke(obj,start)
        for f in range(start-2,start+34):
            u=1.-curve(f,start+3,26.)
            key(obj,f,location=(side*u*(4.97 if level==2 else 3.6),0.,0.),
                rotation_euler=(0.,0.,side*.275*u))
        linear(obj)
        return start
    if obj.name.startswith('p1_'):
        start={'02':622,'03':599,'04':586,'05':649,'06':594}[obj.name[3:5]]
    elif obj.name.startswith('F1 port'):
        start=642+int(obj.name[-1])
    elif obj.name.startswith('Cylinder'):
        start=626 if obj.location.z<50 else 603
    elif obj.name=='Heat shield':
        start=645
    elif obj.name=='Service module adapter':
        start=589
    else:
        raise ValueError(('組立順序未登録',obj.name))
    end=obj.scale.copy()
    for f in range(start,start+19):
        key(obj,f,scale=end*(.0001+.9999*curve(f,start,17.)))
    linear(obj)
    return start


class Erection:
    def __init__(self,cape):
        self.cape=cape
        self.hero=hero=cape.hero
        for z,lock in [(88.,610),(63.,632),(36.,652)]:
            holder=cape.sc.objects[f'Swing arm {z}']
            for f in range(lock-2,lock+31):
                key(holder,f,**articulation(holder,1.-curve(f,lock,29)))
            linear(holder)
        hero.rotation_mode='QUATERNION'
        for f in range(509,693):
            angle=rise(f)
            key(cape.root,f,scale=(scale(f),)*3)
            key(hero,f,rotation_quaternion=Quaternion(X,(angle-1.)*pi/2),
                location=(0.,0.,.154*(1.-angle)))
        linear(hero)
        linear(cape.root)
        self.frames=[scaffold(cape.sc,hero,i) for i in range(3)]
        self.ribs=group(cape.sc,'Paper construction',self.frames)
        self.when={}
        for stage in cape.stages:
            for o in stage.children:
                start=hardware(o)
                for member in [o,*o.children_recursive]:
                    if member.type=='MESH':
                        self.when[member]=start
        if set(cape.surface)!=set(self.when):
            raise ValueError('未検証の外板')
        # 同一の立ち上げ階層を夜と朝が参照する。両レイヤーで投影・被写界深度も同一。
        self.collections=[*cape.collections,self.ribs]

    def update(self,office,dawn,n):
        show=n>510
        for layer,active in ((office,n<DAY_CUT),(dawn,n>574)):
            available(layer,self.cape.vehicle,show and active)
            available(layer,self.ribs,show and n<658 and active)
        available(dawn,self.cape.coast,n>574)
        if show:
            for obj in self.cape.panels:
                for slot in obj.material_slots:
                    mode='DATA' if n>668 else 'OBJECT'
                    if slot.link!=mode:
                        slot.link=mode
            for o,start in self.when.items():
                o.hide_render=o.hide_viewport=n<start
            for i,o in enumerate(self.frames):
                o.hide_render=o.hide_viewport=n>=CLOSURES[i]+28
        return dict(degrees=round(90.*rise(n),5),scale=scale(n),
                    meshes=sum(n>=v for v in self.when.values()))


class Exposure:
    """同じレンズと骨格を用いた夜と朝の撮影を、空から足元へ徐々に引き継ぐ。"""
    def __init__(self,sc,office,dawn):
        import numpy as np
        tree=self.tree=sc.compositing_node_group
        create=tree.nodes.new
        wire=tree.links.new
        self.goal=next(n for n in tree.nodes if n.bl_idname=='CompositorNodeGlare').inputs[0]
        night=next(n for n in tree.nodes if n.bl_idname=='CompositorNodeRLayers')
        night.layer=office.name
        day=create('CompositorNodeRLayers')
        day.layer=dawn.name
        self.night=night.outputs['Image']
        self.day=day.outputs['Image']
        mix=create('ShaderNodeMix')
        mix.data_type='RGBA'
        wire(self.night,mix.inputs[6])
        wire(self.day,mix.inputs[7])
        self.mix=mix.outputs[2]
        w,h=sc.render.resolution_x,sc.render.resolution_y
        y,x=np.ogrid[1:0:h*1j,-1:1:w*1j]
        self.y,self.x=y.astype('f'),x.astype('f')
        self.aspect=h/w
        self.line=(y*1.17-.12*x-.22*x*x+.018*np.sin(16*x-8*y)+.026*np.sin(6*x+11*y)).astype('f')
        self.rgba=np.ones((h,w,4),'f')
        self.matte=bpy.data.images.new('Dawn progress',width=w,height=h,float_buffer=True)
        shape=create('CompositorNodeImage')
        shape.image=self.matte
        wire(shape.outputs[0],mix.inputs[0])
        self.current=None

    def depth(self,n):
        """視線と机の交点から露出の順番を作る。紙の位置をスクリーンに固定しない。"""
        import numpy as np
        from projection import reveal,FOOT
        from workshop import ROOM_Q,SHEET,space
        origin,attitude,lens,*_=reveal(n)
        m=np.asarray((ROOM_Q.inverted()@attitude).to_matrix(),'f')
        local=ROOM_Q.inverted()@(origin-space(SHEET))
        dx=self.x*(18./lens)
        dy=(.5-self.y)*(36.*self.aspect/lens)
        ax,ay,az=[r[0]*dx+r[1]*dy-r[2] for r in m]
        distance=local.z/np.maximum(-az,.0001)
        # 用紙は机のX方向が短辺。角を通過するときに境界を少し柔らかくする。
        edge=np.maximum(np.abs(local.x+ax*distance)-.28125,
                        np.abs(local.y+ay*distance)-.5)
        paper=np.clip(.5-edge/.09,0.,1.)
        near=np.clip(1.42-distance/((origin-FOOT).length*1.16),0.,1.)
        mask=.55*self.line+.24*near+.205*paper
        return np.clip(mask,0.,1.)

    def change(self,n):
        import numpy as np
        link=self.night if n<=574 else self.day if n>=DAY_CUT else self.mix
        if link==self.mix:
            t=np.clip((n-574.-self.depth(n)*(DAY_CUT-586.))/12.,0.,1.)
            self.rgba[:,:,:3]=(t**3*(10.-15.*t+6.*t**2))[:,:,None]
            self.matte.pixels.foreach_set(self.rgba.ravel())
            self.matte.update()
        if link!=self.current:
            self.tree.links.new(link,self.goal)
            self.current=link

