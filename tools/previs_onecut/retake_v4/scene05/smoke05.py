"""固定した煙の物理座標と共通の粒子時計を定義する。"""
from orbit05 import *
import blackout,backlight
from transfer03 import array_hash

def grain(G,w,h):
    y,x=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    edge=1-.032*(x*x+.78*y*y)**2
    mix=curve(G-G5+97,340,36)
    sigma=.016+.006*mix
    z=np.random.default_rng(G).normal(0.,1.,(h,w))
    # 等方のごく細い肩。白色成分と相関を持つ同じ乱数場を一度だけ調整。
    a=.109*mix
    z=(z+a*sum(np.roll(z,j,axis=i)for i in (0,1)for j in (-1,1)))/math.sqrt(1+4*a*a)
    return edge+sigma*z,dict(clock=G,mix=mix,sigma=sigma,coefficient=a,std=float(z.std()*sigma),
                  horizontal=float(np.mean(z[:,1:]*z[:,:-1])),vertical=float(np.mean(z[1:]*z[:-1])))

def film(shot,f,bare=False):
    w,h=shot.sc.render.resolution_x,shot.sc.render.resolution_y
    n=f+97
    shot.bridge.glare.inputs['Strength'].default_value=.14*curve(f,16,36)
    field,state=grain(G5+f,w,h)
    rgba=np.ones((h,w,4),'f')
    image=next(t.image for t in shot.exposure.tree.nodes if t.type=='IMAGE' and t.image and t.image.name.startswith('Lens response'))
    if bare:
        y,x=np.ogrid[-1:1:h*1j,-1:1:w*1j]
        field=1-.032*(x*x+.78*y*y)**2
        state.update(bare=True,sigma=0.)
    rgba[:,:,:3]=field[:,:,None]
    if n<=340 and not bare:
        ref=np.empty_like(rgba)
        image.pixels.foreach_get(ref.ravel())
        assert np.array_equal(ref,rgba)
    else:
        image.pixels.foreach_set(rgba.ravel())
        image.update()
    return dict(state,hash=array_hash(rgba),glare=shot.bridge.glare.inputs['Strength'].default_value)

class Eclipse:
    def __init__(self,shot):
        sc,c=shot.sc,shot.cape
        self.sc=sc
        self.layer=shot.dawn
        self.sky=c.sky
        self.fade=blackout.fading(self.sky)
        self.dark=blackout.void()
        self.lamps=[(o,o.data.energy)for o in c.coast.objects if o.type=='LIGHT']
        assert [o.name for o,v in self.lamps]==link.SUN
        self.group=(*shot.build.collections,)
        self.objects=list(shot.additional)
        self.orders={}
        # 強い発光面の動的な登録・解除を避ける。煙幕内の火の粉は別処理。
        for obj in sorted({*c.surface,*c.coast.objects,*shot.detail.detail,*self.objects},key=lambda o:o.name):
            for slot in obj.material_slots:
                if slot.material:
                    slot.material.cycles.emission_sampling='NONE'
                    self.orders[slot.material.name]='NONE'
        # DATA側に戻った状態で構築しても、f17〜32のOBJECT側の溶接材も抽選対象から外す。
        for m in bpy.data.materials:
            if m.node_tree and any(n.label=='Joint height'for n in m.node_tree.nodes):
                m.cycles.emission_sampling='NONE'
                self.orders[m.name]='NONE'
        self.ash=backlight.Veil(sc,offset=97)
        term=shot.outgoing['terminal']
        self.ash.root.location=term['position_m']
        self.ash.root.rotation_quaternion=term['rotation_quaternion_wxyz']
        assert not self.ash.root.parent
        self.upper=tuple(self.ash.root.children_recursive)
        self.sc.world=self.sky
        self.plate=None

    def dusk(self,n,mask):
        factor=1.-curve(n,344,13)
        for o,energy in self.lamps:o.data.energy=factor*energy
        self.fade.default_value=factor
        self.sc.world=self.layer.world_override=self.dark if n>=357 else self.sky
        for c in self.group:c.hide_render=mask
        return dict(sun=factor,world=self.layer.world_override.name,masked=mask)

    def front(self,f):
        # nの絶対値から係数を毎回復元し、逆順にしても減衰を累積しない。
        t=f-END
        result=self.ash.update(f+97-self.ash.offset)
        if t>0:
            self.ash.coal.depth.default_value*=math.exp(-.062*max(0,t-4)**2)
            self.ash.coal.mass.default_value*=1-.782*curve(t,5,12)
            self.ash.weight.default_value*=1-.905*curve(t,6,14)
            self.ash.bounce.data.energy+=872*curve(t,3,8)*(1-curve(t,12,14))
        return dict(result,t=t,actual_mass=self.ash.coal.mass.default_value,actual_depth=self.ash.coal.depth.default_value,
             actual_density=self.ash.weight.default_value,reference=[list(row)for row in self.ash.root.matrix_world])
