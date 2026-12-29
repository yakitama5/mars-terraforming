"""通し映像のG1起点へ章内時計を変換する。合成やイベントJSONの保存は行わない。"""
import ast
from fractions import Fraction
import json
import math
from pathlib import Path
import runpy
from types import SimpleNamespace

V5 = Path(__file__).resolve().parents[1]
ROOT = V5.parent
V4 = ROOT / 'retake_v4'
OLD = ROOT / 'assets/v4_retake_assets'
MASTER = ROOT / 'assets/v5_retake_assets/master/frames.json'
FPS = 30


def load(path):
    return json.loads(path.read_text())


class Clock:
    def __init__(self, rows):
        self.frames = {s: [] for s in range(1, 8)}
        last = 0
        for g, row in enumerate(rows, 1):
            s = row['scene']
            if not 1 <= s <= 7 or s not in (last, last + 1):
                raise ValueError(f'章順不正 G{g}')
            if row['G'] != g or row['frame'] != len(self.frames[s])+1 or row['k'] != g-1:
                raise ValueError(f'連番不正 G{g}')
            if 'global_pts' in row and Fraction(row['global_pts']) != Fraction(g-1, FPS):
                raise ValueError(f'表示時刻不正 G{g}')
            self.frames[s].append(g)
            last = s
        if last != 7:
            raise ValueError('章が不足')

    def __call__(self, s, f):
        if type(f) is not int or not 1 <= f <= len(self.frames[s]):
            raise ValueError(f'章内時刻不正 S{s} F{f}')
        return self.frames[s][f-1]


def table(path):
    return SimpleNamespace(**runpy.run_path(str(path)))


def mammoth(t):
    # アニメータの接地周期を読む。Blender と NumPy の import は不要。
    tree = ast.parse((V4/'scene02/donor.py').read_text())
    const = {node.targets[0].id: ast.literal_eval(node.value)
             for node in tree.body if isinstance(node, ast.Assign)
             and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id in ('PERIOD', 'STARTS', 'ORDER', 'STRIKE')}
    if const['STRIKE'] != t.STRIKE:
        raise ValueError('接地位相が変更されたため要再計測')
    steps = []
    for limb, phase in zip(const['ORDER'], const['STARTS']):
        n = 0
        while True:
            old = t.STRIKE + const['PERIOD']*(n + (phase-const['STARTS'][-1])/26)
            if old > t.source(t.END):
                break
            if old >= t.STRIKE:
                steps.append((t.output(old), limb))
            n += 1
    return sorted(steps)


def workshop(g):
    t = table(V5/'scene04/timing04.py')
    if t.END != len(g.frames[4]):
        raise ValueError('Scene 4 の時刻表とマスターの長さが異なる')
    tree = ast.parse((ROOT/'v3/drafting.py').read_text())
    funcs = {fn.name: fn for fn in tree.body if isinstance(fn, ast.FunctionDef)}
    # stroke は x=min(長さ,max(0,n-開始))。ruler は curve(n,開始,長さ)。
    stroke = funcs['stroke'].body[0].value
    start = ast.literal_eval(stroke.args[1].args[1].right)
    end = start + ast.literal_eval(stroke.args[0])
    moves = sorted((ast.literal_eval(call.args[1]), ast.literal_eval(call.args[2]))
                   for call in ast.walk(funcs['ruler']) if isinstance(call, ast.Call)
                   and isinstance(call.func, ast.Name) and call.func.id == 'curve')
    return dict(draw=g(4, t.output(start)), lift_pencil=g(4, t.output(math.ceil(end))),
                ruler=[(g(4,t.output(f)), g(4,t.output(f+d))) for f,d in moves],
                wire=g(4, t.WIRE), lift=g(4, t.LIFT), built=g(4, t.BUILT))


def anchors(g, tip):
    t = table(V5/'scene02/timing.py')
    if len(g.frames[2]) != t.END:
        raise ValueError('Scene 2 の時刻表とマスターの長さが異なる')
    ship = load(OLD/'scene01/final01/camera.json')
    tree = ast.parse((V4/'scene02/shot_path.py').read_text())
    rail = next(ast.literal_eval(n.value.args[0]) for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0],'id',None)=='PATH')
    under = max((r for r in rail if t.STRIKE < r[0] < t.TPS), key=lambda r:r[5])[0]
    out = dict(flyby=g(1, math.ceil(ship['first_visible'])),
               pan_peak=g(1, round(ship['peak_pan'][1])), strike=g(2, t.output(t.STRIKE)), release=g(2, t.output(t.RELEASE)),
               under=g(2, t.output(under)), chase=g(2, t.output(t.TPS)), swing=g(2, t.output(t.SWING)),
               steps=[(g(2, f), limb) for f, limb in mammoth(t)])
    old_frames = load(OLD/'master/01/frames.json')
    old_end = sum(r['scene'] == 2 for r in old_frames)
    hit = load(OLD/'scene03/final01/qa/cast.json')['contact']
    out.update(land=g(3, round(hit[1]-old_end)))
    out.update(workshop(g))
    counts = load(OLD/'scene05/final01/qa/countdown.json')
    marks = [r for r in counts if r['beat'] == r['f']]
    if len(marks) != 6 or not marks[-1]['thrust'] > 0:
        raise ValueError('点火未確認')
    ignition = g(5, marks[-1]['f'])
    beats = [g(5, 1)-1+r['f'] for r in marks]
    if beats != list(range(ignition-5*FPS, ignition+1, FPS)):
        raise ValueError('5秒前のカウントと画が不一致')
    vfx = [load(OLD/f'scene05/final01/frames/{f:04}.json').get('vfx', {})
           for f in range(1, len(g.frames[5])+1)]
    def onset(key):
        return g(5, next(f for f, row in enumerate(vfx, 1) if row.get(key, 0) > 0))
    if onset('thrust') != ignition:
        raise ValueError('推力とカウントの不一致')
    out.update(water=onset('pressure'), countdown=beats[:-1], ignition=ignition, cutoff=g(6, 1))
    out.update(liftoff=onset('height'),
               smoke=g(5,next(i for i,r in enumerate(vfx,1) if r.get('front',{}).get('mass',0)>0)))
    contact = load(MASTER.parents[1]/'scene06/biomechanics09/data.json')
    peak = max((r for r in contact if r.get('seat')), key=lambda r: r['seat']['pressure_mm'])
    if tip['first_frame'] != round(tip['first_contact']):
        raise ValueError('初接地と撮影コマの不一致')
    out.update(impact=g(6, tip['first_frame']), radio=g(6, round(peak['t'])))
    flight = load(OLD/'scene07/final01/qa/actual.json')
    out.update(cabin=g(7, next(r['f'] for r in flight if r['weight'] == 1)),
               fade=g(7, next(r['f'] for r in flight if r['fade'] < 1)))
    lo, hi = 1, len(g.frames[7])
    while lo < hi:
        f = (lo + hi) // 2
        hidden = load(OLD/f'scene07/final01/frames/{f:04}.json')['state']['title'][2]
        if hidden:
            lo = f+1
        else:
            hi = f
    out.update(title=g(7, lo))
    tree = ast.parse((V4/'scene07/approach07.py').read_text())
    delay = next(n.value for n in ast.walk(tree) if isinstance(n,ast.Assign)
                 and getattr(n.targets[0],'id',None)=='delay')
    out['follow'] = g(7,int(ast.literal_eval(delay.left.right.args[1])))
    out['window'] = g(7,next(ast.literal_eval(n.value.args[0].elts[0])[0] for n in tree.body
                            if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='TIMING'))
    out['light'] = g(7,next(r['f'] for r in flight if r['weight']>0))
    # カメラ自体は窓外。右縁に外装の明るい帯が初めて現れた画を採る。
    from PIL import Image
    import numpy as np
    frames = load(MASTER)
    counts = {}
    for index in range(out['cabin'],out['window']):
        row = frames[index-1]
        assert row['scene']==7
        with Image.open(ROOT/row['input']) as im:
            strip=np.asarray(im.crop((im.width-6,0,im.width,im.height)))[:,:,:3]
        counts[index]=int((strip.mean(axis=2)>70).sum())
        if counts[index]>=strip.shape[0]*strip.shape[1]*.1:
            out['outside']=index
            break
    out['edge_pixels']=counts
    r0 = flight[out['outside']-g(7,1)+1]['lamps']['strobe_aft']
    out['beacon'] = g(7,next(r['f'] for r in flight if r['f']>out['outside']-g(7,1)+1 and r['lamps']['strobe_aft']>r0))
    controls = load(OLD/'scene02/final02/qa/continuity.json')['controls']
    out['runners'] = [(g(2,t.output(f)),actor,f) for actor,state in controls.items()
        for f in state['contacts'] if under<=f<=t.source(t.END)]
    out['macro'] = g(2,round(min(load(MASTER.parents[1]/'scene02/measure04/trajectory.json')['rows'],key=lambda r:r['focus'])['frame']))
    out['field'] = g(2,next(i for i in range(1,t.END+1) if load(OLD/f'scene02/final02/frames/{i:04}.json')['field_block']))
    out['bridge'] = g(1,table(V5/'scene01/timing01.py').START)
    sky = [load(OLD/f'scene03/final01/frames/{f:04}.json') for f in range(1,len(g.frames[3])+1)]
    out['dusk'] = g(3,next(r['frame'] for r in sky if r['sky']['night']>0))
    out['calm'] = g(3,next(r['frame'] for r in sky if not r['ground']))
    out['sea'] = g(3,next(r['frame'] for r in sky if r['sea']))
    return out


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('contact', type=Path, help='Scene 6 採用版の contact.json')
    print(anchors(Clock(load(MASTER)), load(parser.parse_args().contact)))
