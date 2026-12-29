"""撮影に使った純粋な数式だけを取り出す。bpy や撮影側のグローバルには触れない。"""
import ast
from functools import lru_cache
import hashlib
from pathlib import Path
from types import SimpleNamespace as Box

import numpy as np

from contact26 import filter26
from scene05 import deluge, scud, wind_integral
from spray21 import clearance, flow
from torrent39 import jet

ROOT = Path(__file__).resolve().parents[1]


def extract(scope, path, *names):
    file = ROOT / path
    tree = ast.parse(file.read_text())
    tree.body = [node for node in tree.body if getattr(node, 'name', '') in names
                 or (isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) in names)]
    assert len(tree.body) == len(names), path
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == 'emergence':
            # 撮影スクリプトのローカル import は同じ TABLE を直接供給する。
            node.body = [stmt for stmt in node.body if not isinstance(stmt, ast.ImportFrom)]
        if not isinstance(node, ast.ClassDef):
            continue
        if node.name in ('Flood', 'Torrent'):
            # spray21/facet.py と同様、形状の初期値から四角面の添字までを抽出。
            init, mesh = [next(n for n in node.body if getattr(n, 'name', '') == method)
                          for method in ('__init__', 'mesh')]
            def start(key):
                return next(i for i, stmt in enumerate(init.body) if ast.unparse(stmt).startswith(key+' ='))
            first = start('self.source') if node.name == 'Flood' else start('rng')
            init.body = init.body[first:start('me')] + ast.parse('self.faces = faces').body
            node.body = [init, mesh]
        elif node.name == 'Firemain':
            node.body = [n for n in node.body if getattr(n, 'name', '') != 'update']
    exec(compile(tree, str(file), 'exec'), scope)


class Capture:
    def __init__(self, scene, pad, name, count, material):
        self.count = count

    def show(self, frame, *args):
        return args


@lru_cache(None)
def setup():
    gate = dict(np=np, lru_cache=lru_cache, TABLE=deluge.TABLE)
    extract(gate, 'scene05/steel_mask.py', 'emergence', 'gate')

    def absorb(kind, f, age, r):
        radius = gate['gate'](kind, f, age, deluge.contact(kind, f, age, r))
        return np.where(filter26.keep(kind, f, np.arange(len(age)), age), radius, 0.)

    scope = dict(np=np, hashlib=hashlib, flow=flow, wet=flow.pressure,
                 pulse=scud.pulse, pattern=scud.pattern, drift=wind_integral.drift,
                 scud=scud, deluge=Box(absorb=absorb), Flecks=Capture, drops=lambda: None,
                 flakes=lambda: None)
    extract(scope, '../v3/flight.py', 'curve')
    extract(scope, '../v3/spray.py', 'value_noise', 'OUTLETS', 'travel', 'Flood', 'Torrent', 'Firemain')
    main = scope['Firemain'](None, None)
    scope['spray'] = Box(**scope)
    extract(scope, 'scene05/drizzle.py', 'pressure', 'drops', 'splinters', 'sample')
    scope['drizzle'] = Box(**scope)
    extract(scope, 'scene05/ascent.py', 'smooth')
    extract(scope, 'scene05/skirts.py', 'Rebound')
    extract(scope, 'spray21/ribbon.py', 'at', 'expose')
    extract(scope, 'ignition26/membrane.py', 'cover')
    return main, Box(**scope)


def flecks(p, v, r, ratio):
    # v3/spray.Flecks.show と同じ八面体。幅ゼロの粒は作らない。
    live = r > 0.
    ratio = np.broadcast_to(ratio, len(p))[live, None]
    p, v, r = p[live], v[live], r[live]

    def norm(x):
        return x / np.maximum(.000001, np.linalg.norm(x, axis=1))[:, None]
    u = norm(v)
    s = norm(np.cross(u, [0., .65, .71]))
    t = np.cross(u, s)
    w = u*ratio
    xyz = p[:, None, :] + np.stack([s, -s, t, -t, w, -w], axis=1)*r[:, None, None]
    faces = np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
    ids = faces + 6*np.arange(len(p))[:, None, None]
    return xyz.reshape(-1, 3), np.repeat(v, 6, axis=0), ids.reshape(-1, 3)


def triangles(faces):
    return faces[:, [[0,1,2],[0,2,3]]].reshape(-1, 3)


def meshes(row):
    """頂点・秒速・三角形・実効不透明度。中心コマから前後に線形移動する。"""
    f = row['frame']
    n = f + 97.
    if not 161 < n <= 624:
        return
    main, model = setup()
    new = bool(row.get('torrent39'))
    split = new and 'port7' in row['torrent39']
    if split:
        from surf59 import jet as port
    aerial = new and 'aerosol68' in row['torrent39']
    if aerial:
        from aerosol68 import jet as mist
    if flow.pressure(n) >= .004:
        sheet = main.sheet
        p = sheet.mesh(n)
        v = 30.*(sheet.mesh(n+.5)-sheet.mesh(n-.5))
        p, v = filter26.trim(f, p, v)
        faces = sheet.faces.reshape(10,32,52,7,4)
        if new:
            keep = np.ones(faces.shape[:-1], bool)
            keep[6,:,1:] = False
            if split:
                p, v = port.trim(p, v)
                keep[7,:,port.CUT:] = False
            if aerial:
                p, v = mist.trim(p, v)
                keep[list(mist.PORTS),:,mist.CUT:] = False
            faces = faces[keep]
        yield p, v, triangles(faces.reshape(-1,4)), .97

        fan = main.fan
        if flow.START <= f <= flow.END:
            p, v, c = model.expose(f, fan)
            c, dead = model.cover(f, c.astype('f'))
        else:
            p = fan.mesh(n)
            v = 30.*(fan.mesh(n+.5)-fan.mesh(n-.5))
            dead = np.zeros(len(fan.faces), bool)
            c = np.ones(len(p))
        if new:
            dead.reshape(10,120,26)[6] = True
        ids = triangles(fan.faces[~dead])
        yield p, v, ids, .56*c[ids].mean(axis=1)

    p, v, r, age = model.drops(model.spray, main, f)
    yield *flecks(p, v, r, 1.7+5.*np.exp(-3.2*age)), .97
    p, v, r, age = model.splinters(model.spray, main, f)
    yield *flecks(p, v, r, 1.81), .97
    if 253 < f < 479:
        rebound = model.Rebound(Box(sc=None, cape=Box(root=None), deluge=main))
        yield *flecks(*rebound.update(f)), .97
    if flow.START <= f <= flow.END:
        d = flow.drops(f)
        r = filter26.radii(f, d, clearance.radii(f, d))
        yield *flecks(d['p'], d['v'], r, d['ratio']), .92
    if new and jet.START < f < jet.END:
        if row['torrent39'].get('splashes')==52:
            from spindrift52 import jet as fragmented
            d, _ = fragmented.sample(f)
        else:
            d, _ = jet.sample(f)
        yield *flecks(d['p'], d['v'], d['r'], d['ratio']), .87
    if split and port.START < f < port.END:
        d, _ = port.sample(f)
        yield *flecks(d['p'], d['v'], d['r'], d['ratio']), .87
    if aerial and mist.START < f < mist.END:
        d, _ = mist.sample(f)
        yield *flecks(d['p'], d['v'], d['r'], d['ratio']), .87
