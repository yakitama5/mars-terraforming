"""海から窓越しの照明へ。室内の多灯と発光面が銀の反射を一コマで変えないよう光路を独立に計算する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import still04
from frame04 import *
START=16
FINISH=57
# 窓の外面で、窓台・柱・上部飾りの実測値より内側。外光と同じ方向から現実の開口を通る光だけが候補。
FAR=1.87
BOUNDS=(-.694,1.064,.981,2.292)
WIDTH=.075
def portal(r,w,h):
    p=np.asarray(r['room_m'])
    cam=np.asarray(r['camera_world'])[:3,:3]
    m=(np.asarray(ROTATION.to_matrix()).T@cam).astype('f')
    pitch=36./w/r['lens_mm']
    u=(np.arange(w,dtype='f')[None,:]+.5-w/2)*pitch
    v=(np.arange(h,dtype='f')[:,None]+.5-h/2)*pitch
    x,y,z=[i*u+j*v-k for i,j,k in m]
    assert y.min()>.2 and p[1]<FAR
    d=(FAR-float(p[1]))/y
    X,Z=x*d+float(p[0]),z*d+float(p[2])
    a,b,c,e=BOUNDS
    edge=np.minimum(np.minimum(X-a,b-X),np.minimum(Z-c,e-Z))
    t=np.clip(edge/WIDTH,0.,1.)
    return (t**3*(10.+t*(-15.+6.*t))).astype('f')
class Window(Shot):
    def __init__(self,sc,folder):
        super().__init__(sc,folder)
        self.outer=None
        self.shadow_test=None
        meta=dict(basis=self.config,opening=BOUNDS,far_y=FAR,feather_m=WIDTH,begin=START,end=FINISH,
            code={str(p.relative_to(BASE)):sha(p)for p in [LOCAL/'aperture04.py',LOCAL/'entry04.py']},
            linear='Two Cycles layers before glare, grain, vignette and AgX. No gain.')
        path=folder/'entrance.json'
        if path.exists():assert read(path)==json.loads(json.dumps(meta))
        else:dump(path,meta)
        self.signature=sha(path)
    def split(self):
        sc=self.sc
        outer=self.outer=sc.view_layers.new('Unlit room • direct sea')
        for col in (self.bridge.land,*self.study.collections,*self.build.collections):
            room.available(outer,col,False)
        room.available(outer,self.night,True)
        # ノードの入力は2枚とも、同じ光学と時刻で撮影したscene-linearのCombined。
        tree=self.exposure.tree
        create=tree.nodes.new
        wire=tree.links.new
        plate=create('CompositorNodeRLayers')
        plate.layer=outer.name
        mix=create('ShaderNodeMix')
        mix.data_type='RGBA'
        wire(self.exposure.night,mix.inputs[6])
        wire(plate.outputs['Image'],mix.inputs[7])
        w,h=sc.render.resolution_x,sc.render.resolution_y
        self.alpha=bpy.data.images.new('Measured workshop aperture',width=w,height=h,float_buffer=True)
        self.alpha.colorspace_settings.name='Non-Color'
        self.rgba=np.ones((h,w,4),'f')
        shape=create('CompositorNodeImage')
        shape.image=self.alpha
        wire(shape.outputs[0],mix.inputs[0])
        self.combined=mix.outputs[2]
    def put(self,n,group='frames'):
        # 呼び出し順を変えた検査・再開時にも、非対象時刻は同じ光路で撮る。
        if self.outer is not None:self.outer.use=False
        if self.shadow_test is not None:
            energies,threshold=self.shadow_test
            for lamp,hidden in energies:lamp.hide_render=hidden
            self.sc.cycles.sample_clamp_direct=threshold
            self.shadow_test=None
        early=(group in ('frames','restart','repeat','bare','direct','through')and n<=FINISH)
        bare=early and (n<=START and group not in ('direct','through')or group=='bare')
        row=super().put(n,'bare'if bare else group)
        row['variant']=group
        row['entrance']=self.signature
        row['path']='exterior'if bare else 'standard'
        if group in ('dark','less_clamp'):
            # 比較のみ。室内灯の登録と、直接光の高輝度制限を個別に切り分ける。
            self.shadow_test=([(o,o.hide_render)for o,_ in self.study.lamps.values()],self.sc.cycles.sample_clamp_direct)
            if group=='dark':
                for obj,_ in self.shadow_test[0]:
                    obj.hide_render=True
                    row['lights'].pop(obj.name,None)
            else:
                self.sc.cycles.sample_clamp_direct=130.
                row['clamp'][0]=130.
            row['path']='diagnostic'
        if early and not bare and n<FINISH and group not in ('direct','bare'):
            if self.outer is None:self.split()
            self.outer.use=True
            w,h=self.alpha.size
            gate=portal(self.reference[n],w,h)
            fraction=1.-curve(n,START,FINISH-START) if group!='through'else 1.
            self.rgba[:,:,:3]=(gate*fraction)[:,:,None]
            self.alpha.pixels.foreach_set(self.rgba.ravel())
            self.alpha.update()
            self.exposure.tree.links.new(self.combined,self.exposure.goal)
            self.exposure.current=self.combined
            row.update(path='split',exterior_weight=fraction,fully_open=float(np.mean(gate>.99999)),
                gate_sha256=hashlib.sha256(gate.tobytes()).hexdigest(),layers=[self.office.name,self.outer.name])
        return row
if __name__=='__main__':
    i=sys.argv.index('--')
    still04.Shot=Window
    still04.take(bpy.context.scene,Path(sys.argv[i+1]),sys.argv[i+2])
