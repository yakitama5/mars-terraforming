"""Scene 5 後半。承認フレームからの絶対時間で 3D セットを駆動する。"""
import math
import random

from mathutils import Quaternion, Vector


def _backdrop(scene):
    # Step A の遠景プレート。追跡中も端を引き延ばさないよう余白を確保。
    tree = scene.world.node_tree
    image = next(node for node in tree.nodes if node.type == "TEX_IMAGE")
    source = image.inputs["Vector"].links[0].from_socket
    mapping = tree.nodes.new("ShaderNodeMapping")
    mapping.name = "FlightPlateUV"
    tree.links.new(source, mapping.inputs["Vector"])
    tree.links.new(mapping.outputs["Vector"], image.inputs["Vector"])

    def sample(scale, x, y):
        margin = (1 - scale) / 2
        if max(abs(x), abs(y)) > margin:
            raise ValueError("背景プレートの範囲外")
        mapping.inputs["Scale"].default_value = (scale, scale, 1)
        mapping.inputs["Location"].default_value = (margin + x, margin + y, 0)

    return sample


def plate_uv(scene):
    """実際の Window 座標→背景画像 UV。左下原点、コンポジット前。"""
    inputs = scene.world.node_tree.nodes["FlightPlateUV"].inputs
    return {key: list(inputs[socket].default_value[:2])
            for key, socket in (("scale", "Scale"), ("offset", "Location"))}


def _flow(obj):
    """噴射口に形状を固定し、内部の密度場だけを流す。"""
    nodes = obj.active_material.node_tree.nodes
    mapping = next(node for node in nodes if node.type == "MAPPING")
    scale = mapping.inputs["Scale"].default_value.copy()

    def move(offset):
        mapping.inputs["Location"].default_value = scale * offset

    return move


def _ascent(scene, marks):
    ship = scene.objects["Ascent_SaturnV_Precision"]
    axis = ship.matrix_world.to_3x3() @ Vector((0, 0, 1))
    camera = scene.camera
    eye = camera.location.copy()
    light = scene.objects["Ascent_ExhaustGlow"]
    glow = light.location.copy()
    cloud = scene.objects["Ascent_SonicBoomUmbrella"]
    mist = _flow(cloud)
    jets = [_flow(o) for o in ship.children if o.name.startswith("Ascent_CinemaIgnition")]
    sky = _backdrop(scene)

    def apply(t):
        # 煙柱の乱流は世界座標に残す。カメラは機体より少し遅れて追う。
        delta = axis * (86 * t + 3.2 * t * t)
        ship.location = delta
        camera.location = eye + delta - axis * (7.5 * t - 1.3 * t * t)
        light.location = glow + delta
        light.data.energy = 2800000 * (1 + .048 * math.sin(18 * t))
        sky(.93, .018 * t, .022 * t)
        for jet in jets:
            jet(axis * (27 * t) - delta)
        mist(axis * (8 * t) - delta)
        radius = math.exp(-.75 * t * t)
        cloud.scale = (.33 + .67 * radius, .33 + .67 * radius, .62 + .38 * radius)
        cloud.location.z = 48 + 14 * (1 - cloud.scale.z)
        return {key: point + delta for key, point in marks.items()}

    return apply


def _residual_trail(scene, axis):
    """噴流端から陸側までを、風で弓なりに流れる一続きの散乱体で結ぶ。"""
    import bpy
    from s05_step_a_cuts import _build_domain_warped_fbm

    camera = scene.camera
    near = Vector((0, 0, -4.5)) - axis * 20
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1)
    tube = bpy.context.object
    tube.name = "Onboard_WindShearedTrail"
    tube.rotation_mode = "QUATERNION"
    mat = bpy.data.materials.new("Onboard_ResidualCondensate")
    tube.data.materials.append(mat)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    new = nt.nodes.new
    link = nt.links.new

    def calc(op, a, b):
        node = new("ShaderNodeMath")
        node.operation = op
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                link(value, socket)
        return node.outputs[0]

    def ramp(value, a, b, low, high):
        node = new("ShaderNodeMapRange")
        link(value, node.inputs[0])
        for socket, n in zip(node.inputs[1:5], (a, b, low, high)):
            socket.default_value = n
        return node.outputs[0]

    tc = new("ShaderNodeTexCoord")
    split = new("ShaderNodeSeparateXYZ")
    link(tc.outputs["Generated"], split.inputs[0])
    x, y, z = split.outputs
    # 長軸の両端で偏位をゼロにし、中間高度に横風によるたわみを加える。
    dx, dy, growth, age = [new("ShaderNodeValue").outputs[0] for _ in range(4)]
    bow = calc("DIVIDE", calc("MULTIPLY", z, calc("SUBTRACT", 1, z)), calc("ADD", z, .033))
    cx = calc("SUBTRACT", calc("SUBTRACT", x, .5), calc("MULTIPLY", dx, bow))
    old_wind = ramp(z, .03, .11, 0, 1)
    wind = new("ShaderNodeValue").outputs[0]
    drift = calc("MULTIPLY", wind, calc("MULTIPLY", old_wind, bow))
    cy = calc("SUBTRACT", calc("SUBTRACT", y, .5), calc("ADD", drift, calc("MULTIPLY", dy, bow)))
    radial = calc("SQRT", calc("ADD", calc("MULTIPLY", cx, cx), calc("MULTIPLY", cy, cy)), 0)
    old = ramp(z, .006, .094, 0, 1)
    expansion = calc("ADD", 1, calc("MULTIPLY", old, growth))
    width = calc("MULTIPLY", ramp(z, 0, .12, .027, .016), expansion)
    radius = calc("DIVIDE", radial, width)
    # 同じ気塊の内部構造を維持しながら微速で移流。外縁の細いちぎれ雲も残す。
    coords = new("ShaderNodeMapping")
    link(tc.outputs["Generated"], coords.inputs["Vector"])
    coords.inputs["Scale"].default_value = (240, 240, 1300)
    noise = _build_domain_warped_fbm(nt, coords.outputs["Vector"], .124, 1.15)
    rough = ramp(noise, .34, .66, .89, -.89)
    falloff = ramp(calc("ADD", radius, rough), .28, 1.18, 1, 0)
    mask = calc("MULTIPLY", falloff, ramp(noise, .36, .58, .24, 1))
    # 噴射芯の後ろは風で希薄化する前の濃い流れを保つ。
    core = calc("MULTIPLY", ramp(radius, .22, .92, 1, 0), ramp(z, 0, .15, .91, 0))
    mask = calc("MAXIMUM", mask, core)
    ends = calc("MULTIPLY", ramp(z, 0, .002, 0, 1), ramp(z, .94, 1, 1, 0))
    # 地平側は投影上の重なりが増すため、拡散と霞でコントラストを落とす。
    dilution = calc("DIVIDE", .0044, calc("ADD", 1, calc("MULTIPLY", 18, z)))
    dilution = calc("MULTIPLY", dilution, ramp(z, .075, .4, 1, .43))
    density = calc("MULTIPLY", calc("MULTIPLY", mask, ends), calc("DIVIDE", calc("MULTIPLY", dilution, calc("ADD", 1, calc("MULTIPLY", age, old))), width))
    volume = new("ShaderNodeVolumePrincipled")
    haze = new("ShaderNodeMixRGB")
    haze.inputs[1].default_value = (1, .96, .91, 1)
    haze.inputs[2].default_value = (.75, .86, 1, 1)
    link(old, haze.inputs[0])
    link(haze.outputs[0], volume.inputs["Color"])
    volume.inputs["Anisotropy"].default_value = .08
    shadow = new("ShaderNodeLightPath").outputs["Is Shadow Ray"]
    link(calc("MULTIPLY", density, ramp(shadow, 0, 1, 1, .52)), volume.inputs["Density"])
    link(volume.outputs[0], new("ShaderNodeOutputMaterial").inputs["Volume"])

    # 爆炎と連続して冷却する高温部。発光はノズル直後の乱流にのみ限定。
    hot = calc("MULTIPLY", density, ramp(z, 0, .014, 3.7, 0))
    volume.inputs["Emission Color"].default_value = (1, .54, .19, 1)
    link(hot, volume.inputs["Emission Strength"])
    def move(t):
        # 画面左下に抜ける軌道。背景UVの延長を投影し、画面内に終端を作らない。
        uv = plate_uv(scene)
        u, v = [(p - off) / size for p, off, size in zip(
            (-.06, .02), uv["offset"], uv["scale"])]
        slope = camera.data.sensor_width / camera.data.lens
        ray = Vector(((u - .5 + camera.data.shift_x) * slope,
                      ((v - .5) * 9 / 16 + camera.data.shift_y) * slope, -1))
        far = camera.location + camera.rotation_quaternion @ ray * (1280 + 46 * t)
        span = far - near
        tube.location = (near + far) * .5
        tube.rotation_quaternion = span.to_track_quat("Z", "Y")
        tube.scale = (120, 120, span.length)
        # 微分がエンジン軸と一致する曲線。軸方向に流れ出し、遠端で地表へ戻す。
        tangent = tube.rotation_quaternion.inverted() @ -axis
        gain = .033 * span.length / (240 * tangent.z)
        dx.default_value = tangent.x * gain
        dy.default_value = tangent.y * gain
        wind.default_value = .018 * t
        growth.default_value = .24 * t
        age.default_value = -.28 * t
        coords.inputs["Location"].default_value = (.8 * t, .2 * t, -3.5 * t)
        # 計測点は画面内の煙柱中心。遠端は意図的に画面外。
        h = .03
        bend = h * (1 - h) / (h + .033)
        lateral = Vector((dx.default_value, dy.default_value, 0)) * (240 * bend)
        return near, near + span * h + tube.rotation_quaternion @ lateral

    return move


def _onboard(scene, marks):
    camera = scene.camera
    attitude = camera.rotation_quaternion @ Quaternion((0, 0, 1), math.radians(25))
    camera.data.shift_y -= .147
    earth = _backdrop(scene)
    trail = scene.objects["Onboard_ContinuousPlume"]
    axis = trail.rotation_quaternion @ Vector((0, 0, 1))
    for obj in scene.objects:
        if obj.name.startswith("Onboard_F1Jet"):
            obj.location += axis * 17
            obj.scale.z = 12/29
        elif obj.name.startswith("Onboard_CinemaIgnition"):
            obj.hide_render = True
    trail.hide_render = True
    residual = _residual_trail(scene, axis)
    jets = [(_flow(o), 13 if o.name.startswith("Onboard_F1Jet") else 44)
            for o in scene.objects if o.name.startswith(("Onboard_F1Jet", "Onboard_CinemaIgnition"))]

    def apply(t):
        # 近景は機載カメラと同じ座標系。遠景の視野が広がり、地面が後退する。
        tilt = .0016 * math.sin(23 * t) + .0007 * math.sin(31 * t)
        camera.rotation_quaternion = attitude @ Quaternion((1, 0, 0), tilt)
        earth(.92 + .033 * t, .009 * t + .0008 * math.sin(23 * t), -.011 * t)
        for jet, speed in jets:
            jet(axis * (speed * t))
        scene.objects["Onboard_Exhaust"].data.energy = 110000 * (1 + .062 * math.sin(22 * t))
        # 発射場と地平線は背景画像に含まれ、3Dセット内には存在しない。
        start, mid = residual(t)
        return {"bells": marks["bells"], "trail_start": start, "trail_mid": mid}

    return apply


def _separation(scene, marks):
    axis = scene.objects["Sep_Axis"]
    direction = axis.matrix_world.to_3x3() @ Vector((0, 0, 1))
    rng = random.Random(606)
    pieces, puffs, stages, jets = [], [], [], []
    for obj in axis.children:
        p = obj.location.copy()
        material = obj.active_material.name if obj.active_material else ""
        if material.startswith(("Sep_FoilAlu", "Sep_CharredDebris")):
            spin = Vector([rng.uniform(-3, 3) for _ in range(3)])
            pieces.append((obj, p, Vector(obj.rotation_euler), spin))
        elif material.startswith("Sep_VaporPuff"):
            puffs.append((obj, p, obj.scale.copy()))
        else:
            # 開口環、ベル、灯具、逆噴射も各親段と同じ変位にする。
            stages.append((obj, p, p.z > 0))
            if material.startswith(("Sep_J2BlueIgnition", "Sep_Retro", "Sep_Ullage")):
                jets.append((obj, p, _flow(obj), obj.matrix_world.to_3x3() @ Vector((0, 0, 1)),
                             max(v.co.z for v in obj.data.vertices)))
    assert len(pieces) == 180 and len(puffs) == 5 and len(jets) == 13
    eye = scene.camera.location.copy()
    # レンズシフトで主軸と画面中央が異なるため、中央の視線に沿って引く。
    lens = scene.camera.data
    back = scene.camera.rotation_quaternion @ Vector(
        (-lens.shift_x * lens.sensor_width / lens.lens,
         -lens.shift_y * lens.sensor_width / lens.lens, 1))
    # Step A の注視点は上段の長さの56%。検品には実際の先端を返す。
    nose_z = 9.8 + (marks["nose"].length - 9.8) / .56

    def apply(t):
        # 代表時の開口縁〜J-2下端は9.75。分離直後から相対速度を正に保つ。
        distance = 5.75 * t + .55 * t * t
        spent, upper = -.4 * distance, .6 * distance
        for obj, p, forward in stages:
            obj.location.z = p.z + (upper if forward else spent)
        # 伸びた両端を収めるため撮影距離を滑らかに増やす。回転は固定。
        scene.camera.location = eye + back * (9.8 * t + 2.5 * t * t)
        for obj, p, flow, jet_axis, half in jets:
            shift = upper if p.z > 0 else spent
            length = min(1, (9.75 + distance) / 9.75) if p.z > 0 else min(1, 1 - .45 * t)
            obj.scale.z = length
            obj.location = p + Vector((0, 0, shift)) + obj.matrix_basis.to_quaternion().to_matrix() @ Vector((0, 0, half * (1 - length)))
            flow(jet_axis * (3.2 * t) - direction * shift)
        for obj, p, size in puffs:
            obj.scale = size * (1 + .28 * t)
            obj.location = p * (1 + .22 * t)
        for obj, p, angle, spin in pieces:
            # 氷片は剥離後に半径方向へ散り、間隙が狭い間は外周から放出。
            xy = Vector((p.x, p.y, 0))
            radius = max(3.35, xy.length) + .54 * t * max(0, xy.length - 3.35)
            z = 1.775 + .1 * distance + (p.z - 1.775) * (1 + distance / 9.75)
            obj.location = xy.normalized() * radius + Vector((0, 0, z))
            obj.rotation_euler = angle + spin * t
        return dict(spent_rim=direction * (-3.1 + spent),
                    upper_bells=direction * (6.65 + upper),
                    nose=direction * (nose_z + upper))

    return apply


def prepare(scene, shot, marks):
    pose = {4: _ascent, 5: _onboard, 6: _separation}[shot["cut"]](scene, marks)
    reference = shot["frame"]
    return lambda frame: pose((frame - reference) / 24)
