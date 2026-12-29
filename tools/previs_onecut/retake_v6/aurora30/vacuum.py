"""AURORA のベルと真空噴流。距離は出口原点、船の -Y が下流、単位 m。"""


def distribution(s, d, r2, texture):
    """半径の二乗で薄め、さらに発光寿命で減衰。半径・強度は画作り用。"""
    u = s.calc('MAXIMUM', 0., d)
    bore = s.range(d, -1.41, 0., .36, 1.)
    def layer(radius, spread, power, rate):
        width = s.add(s.mul(radius, bore), s.mul(spread, u))
        w2 = s.mul(width, width)
        exponent = s.add(s.calc('DIVIDE', r2, w2), s.mul(rate, u))
        return s.mul(s.calc('DIVIDE', power, w2), s.calc('EXPONENT', s.mul(-1., exponent)))
    # 白い喉の像が出口の薄青に溶け、青い外側だけやや遠くまで残る。
    throat = s.mul(layer(.37, .21, .196, 1.9), s.range(d, -.98, .47, 1.8, .23))
    ribbon = s.mul(layer(.42, .155, .418, .343), texture)
    skirt = s.mul(layer(.74, .36, .157, .56), texture)
    return throat, ribbon, skirt


def beam(s, point, j):
    from moon_path import SCALE
    velocity = s.value('Axial advection', 0.)
    flux = s.value('Flux', 1.)
    xyz = s.plus(s.node('TexCoord').outputs['Object'], (-point[0], 0., -point[2]))
    x, y, z = s.node('SeparateXYZ', xyz).outputs
    d = s.mul(y, -1.)
    # 同じ開き角の線上で同じ模様を辿る。移流は線に沿う輝度だけに作用する。
    stretch = s.calc('DIVIDE', 1., s.add(.42, s.mul(.155, s.calc('MAXIMUM', 0., d))))
    yz = s.add(s.mul(y, .15), s.mul(velocity, .26))
    stream = s.node('CombineXYZ', s.mul(x, stretch), yz, s.mul(z, stretch)).outputs[0]
    veil = s.noise(stream, 2.35, 2., .52, .08)
    texture = s.range(veil, .30, .70, .69, 1.31)
    r2 = s.add(s.mul(x, x), s.mul(z, z))
    white, blue, edge = distribution(s, d, r2, texture)
    color = s.plus(s.scale((1., .781, .581), white),
                   s.plus(s.scale((.233, .531, 1.), blue), s.scale((.113, .235, .94), edge)))
    # 喉の奥と遠端のみ窓を掛ける。密度・吸収は元の共通体積のゼロを維持。
    window = s.mul(s.range(d, -1.411, -1.28), s.range(d, 12., 18., 1., 0.))
    return s.scale(color, s.mul(s.mul(window, flux), 1./SCALE)), velocity, flux


def fade(f):
    t = max(0., min(1., (f-270)/9.))
    return t**3*(10+t*(-15+6*t))


def alloy(material, part, volume):
    from materials import Shader
    s = Shader(material.node_tree)
    bs = next(n for n in s.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    t = s.value('AURORA entry', 1.)
    def prior(key):
        pin = bs.inputs[key]
        if pin.is_linked:
            return pin.links[0].from_socket
        return tuple(pin.default_value) if pin.type == 'RGBA' else pin.default_value
    # 同じメッシュの3基でも、それぞれのノズル位置で焼けと研磨の斑が変わる。
    p = s.node('TexCoord', object=volume).outputs['Object']
    depth = s.node('SeparateXYZ', p).outputs[1]
    heat = s.range(depth, .04, 1.37)
    grain = s.noise(s.vec('MULTIPLY', p, (1., .19, 1.)), 8., 3., .56, .16)
    stain = s.noise(p, 1.46, 3., .59, .23)
    patch = s.add(s.mul(.65, stain), s.mul(.35, grain))
    # 外被の元画像を残す。口縁、内張り、喉、補強環の材質は open_bells のスロット別。
    metal, rough, emission = {
        'Shell': (.78, .347, 0.), 'Lip': (.91, .204, .058),
        'Liner': (.674, .397, .175), 'Carbon': (.29, .532, .735),
        'Hoop': (.859, .263, .061)
    }[part]
    base = prior('Base Color')
    oxide = s.mix(s.range(patch, .341, .624), (.43, .49, .65), (1.26, 1.06, .81))
    albedo = s.mix(.59, base, oxide, 'MULTIPLY')
    if part == 'Shell':
        albedo = s.mix(.22, albedo, (.264, .254, .243))
    gloss = s.add(rough, s.range(patch, .31, .674, -.089, .099))
    s.set(bs, Base_Color=s.mix(t, base, albedo),
          Metallic=s.mix(t, prior('Metallic'), metal),
          Roughness=s.mix(t, prior('Roughness'), gloss))
    if emission:
        color = s.mix(heat, (.277, .463, .771), (1., .376, .132))
        pooled = s.mul(s.range(patch, .34, .66, .47, 1.23), s.add(.33, s.mul(2., heat)))
        s.set(bs, Emission_Color=color, Emission_Strength=s.mul(t, s.mul(emission, pooled)))
    return t


def decorate(skin):
    def install(ship, take):
        result = skin(ship, take)
        motor = ship.engines
        bells = [next(o for o in ship.items[f'bell_{j}'].children_recursive if o.type == 'MESH')
                 for j in range(3)]
        assert len({o.data for o in bells}) == 1
        slots = bells[0].data.materials
        parts = ['Shell', 'Lip', 'Liner', 'Carbon', 'Hoop']
        assert len(slots) == 5 and all(slots[i].name.startswith(parts[i]) for i in range(1,5))
        controls = []
        for i, part in enumerate(parts):
            material = slots[i].copy()
            slots[i] = material
            controls.append(alloy(material, part, motor.volume))
        update = motor.update
        def light(n, seen, disable=False):
            record = update(n, seen, disable)
            weight = fade(n-40)
            for control in controls:
                control.default_value = weight
            for lamp in motor.lights:
                # 既存の3灯を利用。内壁全体の橙色の照りを弱めて奥行きを残す。
                lamp.data.energy *= 1.-.69*weight
                lamp.data.color = (1.-.31*weight, .259+.267*weight, .056+.453*weight)
            return dict(record, finish=weight)
        motor.update = light
        result['nozzles'] = dict(axes=motor.axes, slots=[m.name for m in slots])
        return result
    return install
