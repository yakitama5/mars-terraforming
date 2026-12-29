"""流れの座標と同じ基準で外皮・放射・吸収を制御する。axial の設計は Claude Code (Opus 5.6)。"""
from materials import Shader
from ascent import smooth, height


class Field(Shader):
    def ramp(self,x,a,b,c,d):
        return self.node('MapRange',x,a,b,c,d,interpolation_type='LINEAR',clamp=True).outputs['Result']

    def stretch(self,p,k):
        return self.vec('MULTIPLY',p,k)

    def offset(self,p,v,t):
        return self.plus(p,self.scale(v,t))


def axial(b, xyz, seconds, depth):
    """戻り値: (低温外皮, 二次燃焼, 密度・吸収) の0〜1乗算マスク。1=元のまま、0=完全に削る。
    外皮は散乱、二次燃焼は放射、3番目は密度と吸収に掛ける。stretchは座標への乗算を想定。"""
    V = 35.1  # 後流の移動と同じ速度 m/s
    inv = lambda x: b.add(1.0, b.mul(-1.0, x))  # 1-x

    # 模様を-Z(下流)へ流すため、参照座標は逆向きの+Zへ送る。両層同速なので点滅しない
    p = b.offset(xyz, (0.0, 0.0, V), seconds)
    q = b.offset(p, (31.7, -18.3, 47.1), 1.0)  # 2層目の相関を切る固定ずらし

    # 横は細かく、Zは約12mに引き伸ばし、丸い斑点を軸沿いの筋に変える
    fine = b.noise(b.stretch(p, (0.80, 0.80, 0.083)), 1.0, 1.0, 0.5, 0.0)  # 幅約0.6〜1.3m
    wide = b.noise(b.stretch(q, (0.45, 0.45, 0.075)), 1.0, 0.0, 0.5, 0.0)  # 幅約2.2mの谷

    # 中間値付近を急峻に切り、斜め視線の積算でも消えない明暗差にする
    tear = b.ramp(fine, 0.44, 0.60, 0.0, 1.0)
    valley = b.ramp(wide, 0.46, 0.60, 0.0, 1.0)
    cut = b.ramp(b.add(b.mul(0.75, valley), b.mul(0.50, tear)), 0.0, 1.0, 0.0, 1.0)

    # 効き: 0〜3mは芯を保持、15〜55mで最大、90mで元に戻す
    env = b.mul(b.ramp(depth, 3.0, 15.0, 0.0, 1.0), inv(b.ramp(depth, 55.0, 90.0, 0.0, 1.0)))
    air = b.mul(env, cut)  # 侵入した空気の量

    # 空気とガスの境目(cut=0.5付近)で最大になる混合帯。ここだけ燃焼を残す
    edge = b.mul(4.0, b.mul(cut, inv(cut)))
    skin = inv(b.mul(0.92, air))                # 外皮は最も深く裂き、丸い輪郭を崩す
    burn = inv(b.mul(0.55, b.mul(env, inv(edge))))  # 谷底と筋の中心は放射を抑える
    dens = inv(b.mul(0.80, air))                # 谷でも2割残し、不自然な空洞を防ぐ
    return skin, burn, dens


def attach(shot,material,core):
    s=Field(material.node_tree)
    v=next(n for n in s.tree.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
    xyz=s.node('TexCoord',object=shot.cape.hero).outputs['Object']
    z=s.node('SeparateXYZ',xyz).outputs[2]
    # 5個の芯は10〜16 mの短い流れ。混合層に切り替わる前に筋を入れる。
    depth=s.mul(z,-1.61 if core else -1.)
    tick=s.value('Shear transport time',0.)
    level=s.value('Outside air',0.)
    skin,light,dense=axial(s,xyz,tick,depth)
    def change(mask):
        return s.add(1.,s.mul(level,s.add(mask,-1.)))
    def apply(key,mask):
        port=v.inputs[key]
        assert port.links
        source=port.links[0].from_socket
        s.out(v,key,s.mul(source,change(mask)))
    # バーナーは煤の少ない明部を保ち、下流だけ縁の放射も退かせる。
    apply('Emission Strength',s.mul(light,s.range(skin,.081,.893,.224 if core else .095,1.)))
    apply('Density',s.mul(dense,s.range(skin,.073,.874,.528,1.)))
    return tick,level


def evaluate(shot,f,group):
    from ascent import RELEASE
    orient=smooth(height(f),2.8,17.)
    active=[]
    for i,(tick,weight)in enumerate(shot.shear):
        tick.default_value=(f-RELEASE)/30.
        scale=.91 if i==0 else 1.
        weight.default_value=0. if group=='stillair' else scale*orient
        active.append(weight.default_value)
    # 反射光を代用する大きな球状の補助灯。濡れた鋼板への円盤状の映り込みだけを除く。
    spheres=[]
    for light in [*shot.burn.fill,*shot.burn.spill]:
        glossy=group=='mirror'
        light.visible_glossy=glossy
        light.data.specular_factor=float(glossy)
        spheres.append(dict(name=light.name,visible=glossy,radius=light.data.shadow_soft_size,
             location=list(light.location),energy=light.data.energy))
    return dict(weight=active,fills=spheres)
