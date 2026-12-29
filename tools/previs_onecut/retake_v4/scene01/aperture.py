"""船の周囲だけを高解像度で積分し、単一露光の光学処理に渡す。"""
from pathlib import Path
import numpy as np
import bpy


class Aperture:
    def __init__(self, sc):
        self.sc = sc
        self.width = sc.render.resolution_x
        self.height = sc.render.resolution_y
        self.pixels = np.zeros((self.height,self.width,4), dtype=np.float32)
        self.image = bpy.data.images.new('Linear area', width=self.width, height=self.height, float_buffer=True)
        self.image.alpha_mode = 'CHANNEL_PACKED'
        tree = sc.compositing_node_group
        glare = next(node for node in tree.nodes if node.type=='GLARE')
        raw = glare.inputs[0].links[0].from_socket
        area = tree.nodes.new('CompositorNodeImage')
        area.image = self.image
        mix = tree.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        tree.links.new(area.outputs['Alpha'], mix.inputs[0])
        tree.links.new(raw, mix.inputs[6])
        tree.links.new(area.outputs[0], mix.inputs[7])
        tree.links.new(mix.outputs[2],glare.inputs[0])

    def integrate(self,path,bounds):
        rd, cy = self.sc.render, self.sc.cycles
        w,h = self.width,self.height
        # 1画素を16×16区画に分解。境界を丸める前に余白を加える。
        factor = 16
        uv = np.array(bounds)
        x,y = np.rint(uv.mean(axis=0)*[w,h]).astype(int)
        y = h-y
        a,b = x-20,y-12
        width,height = 40,24
        assert np.all(np.ptp(uv,axis=0)*[w,h]<[28,12])
        rd.resolution_x,rd.resolution_y = w*factor,h*factor
        rd.use_border = rd.use_crop_to_border = True
        # 正規化座標を単精度から整数へ切り捨てる際の1画素ずれを防ぐ。
        eps = .25/factor
        rd.border_min_x,rd.border_max_x = (a+eps)/w,(a+width+eps)/w
        rd.border_min_y,rd.border_max_y = (b+eps)/h,(b+height+eps)/h
        rd.use_compositing = False
        rd.image_settings.file_format = 'OPEN_EXR'
        rd.image_settings.color_depth = '32'
        rd.image_settings.color_mode = 'RGB'
        rd.filepath = str(path)
        state = cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold = 48,12,.02
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        print('SHOT area',path.name,flush=True)
        raster = bpy.data.images.load(str(path),check_existing=False)
        assert tuple(raster.size)==(width*factor,height*factor), tuple(raster.size)
        values = np.empty((height*factor,width*factor,4),dtype=np.float32)
        raster.pixels.foreach_get(values.ravel())
        bpy.data.images.remove(raster)
        area = values.reshape(height,factor,width,factor,4).mean(axis=(1,3))
        self.pixels.fill(0)
        # 外周6画素の余白内だけで通常画質に戻す。船上では重みは常に1。
        yy,xx = np.indices((height,width))
        edge = np.minimum(np.minimum(yy,height-1-yy),np.minimum(xx,width-1-xx))
        area[:,:,3] = np.clip(edge/5,0,1)
        self.pixels[b:b+height,a:a+width] = area
        self.image.pixels.foreach_set(self.pixels.ravel())
        self.image.update()
        cy.samples,cy.adaptive_min_samples,cy.adaptive_threshold = state
        rd.use_compositing = True
        rd.use_border = rd.use_crop_to_border = False
        rd.resolution_x,rd.resolution_y = w,h
        rd.image_settings.file_format = 'PNG'
        rd.image_settings.color_depth = '8'
        rd.image_settings.color_mode = 'RGB'
        rd.image_settings.compression = 15
        return dict(crop_xywh_bottom=[int(a),int(b),width,height], scale=factor,
                    samples=48, minimum=12, threshold=.02)
