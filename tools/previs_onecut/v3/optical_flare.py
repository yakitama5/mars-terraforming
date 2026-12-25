"""強い点状の逆光に対するレンズ内散乱。光源の投影位置を追い、露光前に合成する。"""
import bpy
import numpy as np


class Glass:
    def __init__(self,sc):
        w,h=sc.render.resolution_x,sc.render.resolution_y
        self.screen=bpy.data.images.new('Internal scattering',width=w,height=h,float_buffer=True)
        self.pixels=np.zeros((h,w,4),'f')
        self.pixels[:,:,3]=1.
        self.x=((np.arange(w,dtype='f')+.5)-.5*w)/w
        self.y=((np.arange(h,dtype='f')+.5)-.5*h)[:,None]/w
        tree=sc.compositing_node_group
        src=next(node for node in tree.nodes if node.type=='GLARE')
        image=tree.nodes.new('CompositorNodeImage')
        image.image=self.screen
        mixer=tree.nodes.new('ShaderNodeMix')
        mixer.data_type='RGBA'
        mixer.blend_type='ADD'
        mixer.inputs[0].default_value=1.
        tree.links.new(src.inputs[0].links[0].from_socket,mixer.inputs[6])
        tree.links.new(image.outputs[0],mixer.inputs[7])
        tree.links.new(mixer.outputs[2],src.inputs[0])
        self.sc=sc
        self.dirty=True

    def update(self,source,gain):
        cam=self.sc.camera
        point=cam.matrix_world.inverted()@source.matrix_world.translation
        if point.z>-.01:
            gain=0.
        if gain<=.00001:
            if self.dirty:
                self.pixels[:,:,:3]=0.
                self.screen.pixels.foreach_set(self.pixels.ravel())
                self.screen.update()
                self.dirty=False
            return {}
        u,v=(float(x*cam.data.lens/(-point.z*cam.data.sensor_width)) for x in point[:2])
        y=self.y-v
        x=self.x-u
        # レンズ反射の弱いゴーストと、光源側だけの色収差を含む回折の筋。
        dist=np.sqrt(x*x+y*y)
        ghost=np.hypot(self.x+u*.635,self.y+v*.635)
        for k,(spread,transmission) in enumerate(((1.12,1.),(.942,.571),(.752,.196))):
            r=dist/spread
            halo=.81/(1.+(r/.129)**2)+4.2/(1.+(r/.052)**2)
            shaft=2.78*np.exp(-np.abs(y)/.0031-np.abs(x)/(.176*spread))
            aperture=14.8*np.exp(-((x/.063)**2+(y/.051)**2))
            glint=.042*np.exp(-np.abs(ghost-.065*spread)/.007)
            self.pixels[:,:,k]=gain*(transmission*(aperture+shaft+halo)+glint)
        self.screen.pixels.foreach_set(self.pixels.ravel())
        self.screen.update()
        self.dirty=True
        return dict(source_xy=[u+.5,.5-v*16/9],power=gain)
