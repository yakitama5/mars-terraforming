"""切り出し範囲より上の機体と設備。元の部品と組立寸法を使用。"""
from math import cos, sin, pi
import struct
import zlib
import numpy as np


def gallery(folder, index, size):
    # この8部品は FBX 7400、単一メッシュ、三角形化済み、格納軸が Z 上。
    data = next(folder.glob(f'p1_{index:02}_*.fbx')).read_bytes()
    if struct.unpack_from('<I', data, 23)[0] != 7400:
        raise ValueError(index)

    def array(tag, kind):
        start = data.index(tag) + len(tag)
        if data[start:start+1] != kind.encode():
            raise ValueError((index, tag))
        n, packed, length = struct.unpack_from('<III', data, start+1)
        payload = data[start+13:start+13+length]
        return np.frombuffer(zlib.decompress(payload) if packed else payload,
                             dtype='<'+kind, count=n).reshape(-1, 3)

    p = array(b'Vertices', 'd')
    faces = array(b'PolygonVertexIndex', 'i').copy()
    if (faces[:, :2] < 0).any() or (faces[:, 2] >= 0).any():
        raise ValueError(index)
    faces[:, 2] = ~faces[:, 2]
    if index == 4:  # v2_asset_loader の軸補正
        p = p @ rotate(pi/36, 1).T
    p = (p - p.min(0)) / np.ptp(p, axis=0)
    return ((p - [.5, .5, 0]) * size)[faces]


def rotate(a, axis=2):
    return np.roll([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]],
                   (axis-2, axis-2), axis=(0, 1))


def rings(points):
    a, b = points[:-1], points[1:]
    c, d = np.roll(a, -1, axis=1), np.roll(b, -1, axis=1)
    return np.stack([a, c, d, d, b, a], axis=2).reshape(-1, 3, 3)


def profile(rows, count=48):
    z, radius = np.asarray(rows).T
    a = np.arange(count) * (2*pi/count)
    p = radius[:, None, None] * np.stack((np.cos(a), np.sin(a), a*0), axis=1)
    p[:, :, 2] = z[:, None]
    return rings(p)


def shell():
    # v4/s04_launchpad._load_trimmed_saturn_v、scene4_v2.split_stack。
    # 段間と機材部は実部品に置換されている。
    parts = []
    for line in [[(47, 5.03), (52, 5.03)], [(52, 5.05), (61.5, 5.05)],
                 [(61.5, 5.03), (76, 5.03)], [(82.8, 3.45), (87.5, 3.45), (92.2, 2.4)],
                 [(96.6, 1.98), (100.5, 1.96), (104.2, .48)],
                 [(105.8, .4), (109.2, .32), (110.54, .04)]]:
        parts.append(profile(line))
    for z, r, s, h in [(52.1, 5.03, 5.16, .35), (61.4, 5.03, 5.16, .35),
                       (69, 5.03, 5.14, .3)]:
        parts.append(profile([(z-h/2, r), (z-h/2, s), (z+h/2, s), (z+h/2, r)]))
    parts.append(profile([(82.8, 3.55), (82.875, 3.55), (82.875, 3.42)]))
    parts.append(profile([(96.6, 2.04), (96.625, 2.04), (96.625, 1.94)]))
    # 4組の縦材と頂部の支柱
    for a in np.arange(4)*pi/2 + pi/4:
        for z0, z1, r0, r1, dx, dy in [(47, 49, 5.08, 5.08, .26, .31),
                                       (102.6, 106.2, 1.10, .38, .07, .07)]:
            box = np.array([[dx, dy, 0], [-dx, dy, 0], [-dx, -dy, 0], [dx, -dy, 0]])
            xyz = box + np.array([[r0, 0, z0], [r1, 0, z1]])[:, None]
            parts.append(rings(xyz) @ rotate(a).T)
    yield np.concatenate(parts) * [1.3, 1.3, 1]
    for z, r in [(41.87, 6.32), (47.13, 6.32), (82.67, 4.27), (82.93, 4.27)]:
        yield profile([(z-.125, 0), (z-.125, r), (z+.125, r), (z+.125, 0)], 64)
    # v3/mobile.fairing
    yield profile([(91.925, 3.032), (92.163, 3.077), (92.183, 3.149), (92.231, 3.154),
                   (92.24, 3.111), (92.29, 3.079), (92.326, 3.081), (92.72, 2.937),
                   (92.749, 2.977), (92.803, 2.951), (92.81, 2.916), (93.351, 2.716),
                   (93.415, 2.72), (93.448, 2.747), (93.508, 2.699), (93.589, 2.558),
                   (93.64, 2.423), (96.262, 2.43), (96.339, 2.571), (96.404, 2.647),
                   (96.611, 2.671), (96.643, 2.661), (96.651, 2.606), (96.875, 2.436)], 160)


def complete(assets, pad, rocket):
    folder = assets / 'v2_gallery_models'
    rocket.extend(shell())
    for i, size, z in [(2, (13.3, 13.3, 5), 42), (3, (12.85, 12.85, 6.8), 76),
                       (4, (5.8, 5.8, 4.4), 92.2)]:
        rocket.append(gallery(folder, i, size) + [0, 0, z])
    cable = gallery(folder, 5, (31, .52, .28)) @ rotate(-pi/2, 1).T + [-3, -5.9, 21]
    rocket.append(cable[cable[:, :, 2].min(1) >= 11])
    rocket.append(gallery(folder, 6, (.55, 1.14, 1.1)) + [0, -2.85, 94])
    pad.append(gallery(folder, 7, (4, 25, 7)) @ rotate(2.275).T + [22, 1, 103])
    # v3/launch_bank は scene5_v2 の F70 の姿勢を使用。
    # orbit05.timing の最後の回転は F132。以後は退避したまま。
    for i, z, x, reach in [(8, 88, 19.78, 6.06), (9, 63, 16, 3.94), (9, 36, 16, 4)]:
        pivot = np.array([13.45, -.58, z])
        pos = pivot + rotate(-1.32) @ ([x, -1, z] - pivot)
        arm = gallery(folder, i, (2.2, 9.4, 2.4)) @ rotate(pi/2).T - [4.4+reach, 0, 0]
        pad.append(arm @ rotate(-1.39).T + pos)
        tubes = arm_pipes(z)
        pad.append(tubes @ rotate(-1.39).T + pos)
    pad.append(gantry())
    t = np.linspace(-pi/2, pi/2, 12)
    pad.append(profile(np.stack([121.4 + .3024*np.sin(t), .3024*np.cos(t)], axis=1), 24)
               + [19.4, 1.5, 0])


def pipe(radius, *points):
    # v3/mobile の POLY 配管。端面もふさぐ。
    p = np.asarray(points, dtype=float)
    tangent = np.gradient(p, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    axis = np.eye(3)[np.argmin(np.max(np.abs(tangent), axis=0))]
    u = np.cross(tangent, axis)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(tangent, u)
    a = np.arange(8)[None, :, None] * (pi/4)
    shell = p[:, None] + radius*(u[:, None]*np.cos(a) + v[:, None]*np.sin(a))
    return rings(np.concatenate([np.tile(p[:1], (1, 8, 1)), shell, np.tile(p[-1:], (1, 8, 1))]))


def arm_pipes(z):
    length = 14.36 if z == 88 else 12.73
    coupling = {88: 15.61, 63: 13.24, 36: 13.32}[z]
    tubes = [pipe(.492, (-coupling+.96, 0, 1.26), (-coupling, 0, 1.26)),
             pipe(.553, (-coupling+.354, 0, 1.26), (-coupling+.188, 0, 1.26)),
             pipe(.24, (.1, 0, -.43), (-8.2, 0, .2)),
             pipe(.149, (-.45, -.61, 2.75), (-8, -.61, 2.75),
                  (-10, -.61, 2.35), (-13, -.61, 2.35))]
    for side in [-1, 1]:
        y = .64*side
        tubes.append(pipe(.14, (-.1, y, 1), (-6.4 if z == 88 else -4.4, y, 1)))
        for j in range(3):
            tubes.append(pipe(.104, *((-length*v/30, side*(1.14+j*.34),
                                       .55-2.39*sin(v*pi/30)*(1-j*.32)) for v in range(31))))
    return np.concatenate(tubes)


def gantry():
    # steel_geometry に含まれない高さ11m以上の踊り場と手摺。
    tubes = []
    for z in range(15, 101, 5):
        u = z+.94
        for y in (-5.81, 8.72):
            tubes.append(pipe(.189, (13.1, y, z), (25.62, y, z)))
            tubes.append(pipe(.063, (13.1, y, u), (25.62, y, u)))
            for x in (13.1, 16, 18.5, 20.73, 23.1, 25.62):
                tubes.append(pipe(.059, (x, y, z), (x, y, u)))
            if z > 15:
                for x, r in ((17.79, .119), (21.36, .117)):
                    tubes.append(pipe(r, (x, y, z), (x, y, z-5)))
            for j in range(7):
                h = z-j*.71
                if h > 11.07:
                    tubes.append(pipe(.068, (21.36, y, h), (22.55, y, h)))
        for x in (13.1, 25.62):
            tubes.append(pipe(.224, (x, -5.81, z), (x, 8.72, z)))
            tubes.append(pipe(.081, (x, -5.81, u), (x, 8.72, u)))
    for z in (28, 53, 77, 94):
        for h in np.linspace(z, z+5, 17):
            tubes.append(pipe(.096, (17.05, -3, h), (20.56, -3, h)))
    return np.concatenate(tubes)
