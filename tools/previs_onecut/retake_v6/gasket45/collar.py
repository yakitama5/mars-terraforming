"""I31。既存のホース芯と前当てに共通の受け座、蛇腹の堆積と擦れを付ける。"""
import numpy as np
import pack
from pack import WEB, SEAL, ALLOY, SLEEVE
from materials import Shader
from base06 import S

# 高さ、半径 mm、次の帯の材質、谷への堆積、擦れる縁。
# 肩の布に埋まる裾から折り返し、ゴムの受け、締輪へ。締輪は袖より上に出す。
BASE = [
    (1291, 23, WEB, .45, 0), (1301, 32, WEB, .29, 0),
    (1306, 34, WEB, .1, 0), (1310, 34, WEB, .18, 0),
    (1312, 33, WEB, .42, 0), (1313, 30, SEAL, .75, 0),
    (1314, 29, SEAL, .52, 0), (1318, 29, SEAL, .19, 0),
    (1320, 27, SEAL, .16, 0), (1321, 24, ALLOY, .68, 0),
    (1322, 25.5, ALLOY, .08, 1), (1328, 25.5, ALLOY, .1, .4),
    (1330, 24.4, SEAL, .15, 1), (1331, 22, SEAL, .5, 0),
    (1333, 22, WEB, .42, 0), (1335, 21.5, SLEEVE, .14, 0),
]


def weather(m, metal):
    """型紙に固定した凹みと縁のマスク。均質な黒線を避け、汚れで反射も抑える。"""
    s = Shader(m.node_tree)
    p = next(n for n in s.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    coord = s.node('Attribute', attribute_name='Pattern').outputs['Vector']
    dirt, lip, zone = s.node('SeparateXYZ',
        s.node('Attribute', attribute_name='Regolith').outputs['Vector']).outputs
    stain = s.noise(coord, 57., 3, .66, .18)
    grit = s.noise(coord, 232., 2, .62)
    patch = s.range(stain, .33, .67, .34, .96)
    dust = s.mul(dirt, s.add(patch, s.range(grit, .33, .65, -.14, .15)))
    wear = s.mul(lip, s.range(grit, .38, .61, .12, 1.))
    base = p.inputs['Base Color'].links[0].from_socket
    if metal:
        value = s.add(s.range(stain, .32, .65, .55, .81), s.mul(.26, wear))
        rough = s.add(s.range(stain, .3, .72, .43, .60), s.mul(-.118, wear))
        s.set(p, Metallic=s.range(dust, .0, .85, .81, .29),
              Roughness=s.add(rough, s.mul(.14, dust)))
    else:
        value = s.add(1., s.mul(zone, s.range(grit, .31, .66, -.17, .01)))
        rough = p.inputs['Roughness'].links[0].from_socket
        s.set(p, Roughness=s.add(rough, s.mul(.12, dust)))
    s.set(p, Base_Color=s.mix(dust, s.scale(base, value), (.094,.084,.071)))
    bump = next(n for n in s.tree.nodes if n.type == 'BUMP')
    texture = bump.inputs['Height'].links[0].from_socket
    s.set(bump, Height=s.mix(s.mul(zone,.48), texture, grit),
          Distance=.095*.001*S if metal else bump.inputs["Distance"].default_value)


class Collar(pack.Pattern):
    def grid(self, points, weights, slots, loop=False):
        if not loop:
            return super().grid(points, weights, slots)
        # life31 の上15山のうち最初の1山を受け座に置換。末端を一つの軸に
        # 揃えて内側の折れを防ぎ、元の断面の重みを高さで補間する。
        assert points.shape == (103,40,3)
        h = np.array([row[0] for row in BASE])
        start = 15
        centre = points[start].mean(0)
        unit = (points[start]-centre)/20.6
        axis = np.cross(unit[0],unit[10])
        foot = centre+(h[:,None]-centre[2])*axis/axis[2]
        new = foot[:,None,:]+unit*np.array([r[1] for r in BASE])[:,None,None]
        z = points[:start+1,:,2].mean(1)
        bind = np.stack([np.interp(h,z,col) for col in weights[:start+1,0].T],1)
        skin = np.repeat(bind[:,None,:],40,axis=1)
        bands = np.repeat([[r[2]] for r in BASE],40,axis=1)
        mask = np.zeros((len(points),40,3))
        mask[:,:,2] = 1
        a = np.arange(40)*np.pi/20
        for i in range(14):
            # 上を向いた谷の斜面に偏らせ、山の白い繊維を残す。
            j = start+5*i
            load = .83+.11*np.sin(1.73*i+2*a)+.05*np.cos(5*a-.39*i)
            mask[j:j+5,:,0] = np.array([.47,.87,.32,.055,.12])[:,None]*load
        mask[85:,:,0] = np.array([.38,.16,.12,.56,.33,.63,.14,.18,.66,
                                   .52,.11,.15,.33,.86,.68,.24,.16,.53])[:,None]
        mask[85:,:,1] = np.array([0,0,0,0,0,.1,1,.65,.05,.15,.9,.31,1,0,0,0,0,0])[:,None]
        lower = np.repeat([[(*r[3:],1)] for r in BASE],40,axis=1)
        self.deposit = np.concatenate([np.zeros((len(self.vertices),3)),
                                       lower.reshape(-1,3),mask[start:].reshape(-1,3)])
        super().grid(np.vstack([new,points[start:]]),np.vstack([skin,weights[start:]]),
                     np.vstack([bands,slots[start:]]),True)

    def link(self):
        gear = super().link()
        mesh = gear.data
        attr = mesh.attributes.new('Regolith','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',self.deposit.astype('f').ravel())
        for slot in (ALLOY,SLEEVE,WEB):
            weather(mesh.materials[slot],slot==ALLOY)
        mesh.update()
        return gear


def fit(body):
    cut = Collar(body)
    cut.panel()
    indices = cut.hose()
    return cut.link(), indices
