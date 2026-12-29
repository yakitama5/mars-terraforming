"""機体外板に沿う霜の群れ。物理時刻pだけから露光中の座標と自転を得る。"""
import numpy as np
from ascent import state, height
from ignition26 import brine

GROUPS, PIECES = 112, 72
N = GROUPS * PIECES


class Shards(brine.Ice):
    def __init__(self):
        rng = np.random.default_rng(56742026)
        group = np.repeat(np.arange(GROUPS), PIECES)
        batch = lambda lo, hi: rng.uniform(lo, hi, GROUPS)[group]
        # 上段の破断列と、画面の上端を横切る低い継ぎ目。小粒は割れた場所に集まる。
        high = group % 5 == 0
        # 推力が安定すると、固定が外れる前からタンク下の接合部に割れが走る。
        self.on = batch(321., 418.) + rng.gamma(1.5, 2.95, N).clip(0.,14.)
        angle = np.deg2rad(batch(53., 156.) + rng.normal(0., 1.7, N))
        self.radial = np.column_stack((np.cos(angle), np.sin(angle), np.zeros(N)))
        self.right = np.cross(self.radial, (0., 0., 1.))
        jitter = rng.normal(0., .19, N)
        self.local = np.where(high, batch(25., 37.), batch(16.9, 22.85)) + jitter
        start = np.array([state(t) for t in self.on])
        self.origin = self.radial*6.598
        self.origin[:,2] = start[:,0] + self.local
        out = batch(4.67, 7.23) + rng.normal(0.,.72,N)
        self.impulse = self.radial*np.maximum(4.56,out)[:,None]
        self.impulse += self.right*(batch(-1.32,1.18) + rng.normal(-.15, .87, N))[:,None]
        self.impulse[:,2] = start[:,1] + rng.normal(-.18, .65, N)
        self.rng = rng.uniform(-np.pi, np.pi, (N,1))
        self.spin = rng.uniform(-15., 15., (N,1))
        size = rng.random(N)
        self.coarse = size > .867
        # 1～4 cm の霜に、十数 cm の板氷と少数の大きな薄片と、光を散らす粒を混ぜる。
        self.size = np.where(self.coarse, rng.uniform(.058,.128,N),
                             .009+.048*(size/.867)**2.08)[:,None]
        # 破断列の中に、遠くからも見分けられる広い一片をわずかに残す。
        self.size += (.039*brine.limit((size-.975)/.021))[:,None]
        self.drag = np.maximum(.224,.29 + .94*(1.-self.size/.13))
        self.g = np.array([0.,0.,-9.81])
        self.drift = np.array([-1.39,.315,.09])
        self.life = rng.uniform(1.5, 2.93, (N,1))
        self.aspect = rng.uniform(.34, .89, (N,1))
        self.kinds = np.where(self.coarse, 1, np.where(size > .4, 0, 2))

    def flight(self, f):
        p,v,r,u = super().flight(f)
        # 鋼材に達する軌跡は、機体の裾の手前または散水雲で消す。
        dz = p[:,2]-height(f)
        radius = np.linalg.norm(p[:,:2], axis=1)
        gap = np.minimum(np.maximum(dz-16.,radius-7.42),
                         np.maximum(dz-13.,radius-9.10))
        gap = np.minimum(gap, np.maximum(dz-10., radius-9.70))
        r *= brine.limit(((gap-1.17*r[:,0])/.29)[:,None])
        return p,v,r,u


def ice_shader(kind):
    from materials import material
    name, rgb, rough, coat, trans = [
        ('Chipped hoarfrost',(.89,.966,1.),.30,.37,.018),
        ('Blue daylight | fractured glaze',(.76,.916,1.),.164,.58,.11),
        ('Snow-white rime',(.986,.993,1.),.51,.15,.0)][kind]
    mat,s,out = material(name)
    p = s.node('BsdfPrincipled')
    s.set(p, Base_Color=rgb, IOR=1.31, Roughness=rough, Coat_Weight=coat,
          Coat_Roughness=rough*.52, Transmission_Weight=trans)
    s.out(out,'Surface',p.outputs[0])
    return mat


class Shed(Shards):
    def __init__(self,shot):
        import bpy, spray
        super().__init__()
        base = np.array([(0,1,4),(1,0,5),(1,2,4),(2,1,5),(2,3,4),(3,2,5),(3,0,4),(0,3,5)])
        faces = (base[None]+6*np.arange(N)[:,None,None]).reshape(-1,3)
        mesh = bpy.data.meshes.new('LOX shell | laminated ice')
        mesh.from_pydata([(0.,0.,0.)]*(N*6), [], faces.tolist())
        self.obj = spray.build(shot.sc, shot.cape.root, 'Tank | shear breaks in frost', mesh, ice_shader(0))
        for i in (1,2):
            mesh.materials.append(ice_shader(i))
        mesh.polygons.foreach_set('material_index',self.kinds.repeat(8).astype('i'))
        mesh.update()
        self.obj.hide_viewport = self.obj.hide_render = True
        # 青空の天頂からの拡散光を氷に限定。正面は乳白、裏側はエンジンの反射を残す。
        import plume
        targets = bpy.data.collections.new('Sun and soft sky | rime only')
        targets.objects.link(self.obj)
        self.sky = plume.light(shot.sc, shot.cape.root, 'Ice | skylight', (.74,.88,1.), 8.,
                               (-3.,14.,27.))
        self.sky.light_linking.receiver_collection = targets
        self.sky.data.energy = 22900.
        self.sky.visible_camera = self.sky.visible_glossy = False

    release = brine.Shed.release
