"""原画の幾何、対照、近傍ノイズを比較。Python 3.14, numpy と Pillow。"""
import json
import math
import hashlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont, ImageDraw

HERE = Path(__file__).resolve().parent
HOME = HERE.parents[1]
V3 = HOME/'assets/v2_gallery_models/_pipeline_runs/v3'
ROOT = HOME/'assets/v4_retake_assets/scene01'/sys.argv[1]
QA = ROOT/'qa'
QA.mkdir(exist_ok=True)
font = ImageFont.truetype('/System/Library/Fonts/SFNSMono.ttf', 14)
camera = json.loads((ROOT/'camera.json').read_text())
rows = camera['rows']
frames = {int(r['frame']):r for r in rows if r['frame'].is_integer()}
mars = np.array(json.loads((ROOT/'end_state.json').read_text())['mars_center'])
unit = np.array([math.sin(math.radians(51))*math.cos(math.radians(25)),
                 math.cos(math.radians(51))*math.cos(math.radians(25)), math.sin(math.radians(25))])


def save(name, obj):
    (QA/name).write_text(json.dumps(obj, indent=1, allow_nan=False))


def project(r):
    k = r['lens_mm']*1280/r['sensor_mm']
    view = np.linalg.inv(r['camera_world'])
    ship = (view@np.array(r['ship_world']))[:3,3]
    planet = (view@np.r_[mars,1])[:3]
    # 球に接する視線の円錐の断面。船中心から投影輪郭までの符号付き最短距離。
    def uv(p):
        return np.array([640,360])+np.array([-k,k])*p[:2]/p[2]
    norm = np.linalg.norm(planet)
    z = planet/norm
    x = np.cross(z,[0,1,0])
    x /= np.linalg.norm(x)
    y = np.cross(z,x)
    theta = np.linspace(0,2*math.pi,4096,endpoint=False)
    radius = math.asin(17400/norm)
    rays = z[:,None]+math.tan(radius)*(x[:,None]*np.cos(theta)+y[:,None]*np.sin(theta))
    rim = [640,360]+rays[:2].T/rays[2,:,None]*[-k,k]
    center = uv(ship)
    limb = np.linalg.norm(rim-center,axis=1).min()
    if np.dot(ship,z)/np.linalg.norm(ship)>math.cos(radius):
        limb *= -1
    a,b = np.array(r['bounds'])*[1280,720]
    return dict(frame=int(r['frame']), center=center.tolist(), bbox=[*a,*b], width=b[0]-a[0],
                height=b[1]-a[1], depth=-ship[2], planet_center=uv(planet).tolist(),
                planet_diameter=np.ptp(rim[:,1]), limb=limb, clearance_m=norm-17400-np.linalg.norm(ship))


def inertia():
    t = np.array([r['time_s'] for r in rows])
    u = np.clip((t-6.5)/4.5,0,1)
    shift = 9000*(t-8.75-4.5*u**4*(2.5-3*u+u*u)-np.maximum(0,t-11))
    pos = np.array([r['ship_world'] for r in rows])[:,:3,3]+shift[:,None]*unit
    speed = np.linalg.norm(np.diff(pos,axis=0)*60,axis=1)
    for i,r in enumerate(rows):
        r.update(origin_m=(unit*shift[i]).tolist(), inertial_ship_m=pos[i].tolist(),
                 inertial_eye_m=(unit*shift[i]+r['position_m']).tolist(),
                 fov_x=2*math.atan(r['sensor_mm']/(2*r['lens_mm'])))
    save('inertia.json', rows)
    return [speed.min(),speed.max()]


def load(n, group='keys'):
    path = ROOT/group/f'{n:04}.png'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads(path.with_suffix('.json').read_text())['sha256']
    im = Image.open(path).convert('RGB')
    assert im.size==(1280,720)
    return im


def grid(name, items, columns, size):
    w,h = size
    sheet = Image.new('RGB',(w*columns,(h+22)*math.ceil(len(items)/columns)), '#121821')
    draw = ImageDraw.Draw(sheet)
    for i,(label,im) in enumerate(items):
        x,y = i%columns*w,i//columns*(h+22)
        sheet.paste(im.resize(size,Image.Resampling.NEAREST if w>im.width else Image.Resampling.LANCZOS),(x,y+22))
        draw.text((x+5,y+2),str(label),font=font,fill='white')
    sheet.save(QA/name)


def board():
    story = HOME.parents[1]/'docs/opening-previs/storyboard-v5/frames'
    for i,ns in enumerate(((42,56),(85,100,117,132),(160,196,210,220,230,240),(260,280,300,316,325,330,331,345,355,360)),1):
        original = Image.open(next(story.glob(f'{i:02}_*.jpg')))
        items = [('Storyboard v5',original),('v3 F'+str(ns[-1]),Image.open(V3/f'scene01_720p30_mb_v3/{ns[-1]:04}.png'))]
        items += [(f'v4 F{n}',load(n)) for n in ns]
        grid(f'cut{i}.jpg',items,2,(576,324))


def crop(im,x,y,w,h):
    return im.crop((x-w//2,y-h//2,x+w//2,y+h//2))


def luma(im):
    return np.asarray(im)@[.2126,.7152,.0722]


def analyze():
    projected = []
    previous = None
    tiles = []
    for n in range(196,361):
        r = project(frames[n])
        projected.append(r)
        img = load(n)
        x,y = np.rint(r['center']).astype(int)
        a,b,c,d = r['bbox']
        region = luma(img.crop((math.floor(a)-1,math.floor(b)-1,math.ceil(c)+1,math.ceil(d)+1)))
        r.update(mean=region.mean(),peak=region.max())
        if n<300:
            continue
        null = load(n,'control')
        # 同じ全天座標の固定領域。船と対照の差、および対照の時間差を分離する。
        actual,empty = [crop(im,451,468,18,12) for im in (img,null)]
        value,bg = luma(actual),luma(empty)
        diff = abs(value-bg)
        local = abs(luma(crop(img,451,450,18,12))-luma(crop(null,451,450,18,12)))
        r.update(total=diff.sum(),maximum=diff.max(),noise_total=local.sum(),noise_max=local.max())
        if diff.sum():
            yy,xx = np.indices(diff.shape)
            r['centroid'] = [(diff*(xx+442.5)).sum()/diff.sum(),(diff*(yy+462.5)).sum()/diff.sum()]
        if previous is not None:
            old,old_bg = previous
            r.update(adjacent=abs(diff-old).sum(),delta_total=diff.sum()-old.sum(),
                     delta_max=diff.max()-old.max(),control_adjacent=abs(bg-old_bg).sum())
        previous = diff,bg
        triple = Image.new('RGB',(56,12))
        triple.paste(actual)
        triple.paste(empty,(19,0))
        triple.paste(Image.fromarray(np.clip(4*diff,0,255).astype('uint8')),(38,0))
        tiles.append((f"F{n}   sum {diff.sum():5.1f}   peak {diff.max():4.1f}", triple))
    save('projection.json',projected)
    for i in range(0,len(tiles),21):
        grid(f'compare{300+i}.png',tiles[i:i+21],3,(336,72))
    grid('passage.png',[(n,crop(load(n),429,460,380,158)) for n in range(196,256,3)],4,(380,158))
    grid('tail.png',[(n,crop(load(n),458,464,60,30)) for n in range(255,300)],5,(240,120))
    grid('inspect.jpg',[(n,load(n,'inspect')) for n in range(1,10)],3,(480,270))
    return projected


def graph(series):
    fields = ('width','peak','mean','limb','center_x','center_y','total','maximum','centroid_x','centroid_y',
              'adjacent','control_adjacent','noise_total')
    canvas = Image.new('RGB',(1110,len(fields)*105),'#131b23')
    g = ImageDraw.Draw(canvas)
    for i,name in enumerate(fields):
        line = []
        for r in series:
            if name in r:
                line.append((r['frame'],r[name]))
            elif name.endswith(('_x','_y')) and name[:-2] in r:
                line.append((r['frame'],r[name[:-2]][int(name.endswith('_y'))]))
        lo,hi = min(v for n,v in line),max(v for n,v in line)
        top = i*105
        g.text((8,top+3),f'{name}   {lo:.3f} .. {hi:.3f}',font=font,fill='white')
        start = line[0][0]
        def x(n):
            return 30+1040*(n-start)/(360-start)
        for f in (start,220,240,260,280,300,316,331,345,360):
            if f>=start:
                g.line((x(f),top+21,x(f),top+84),fill='#526575')
                g.text((x(f)-15,top+84),str(f),font=font,fill='white')
        g.line([(x(f),top+82-60*(v-lo)/max(1e-8,hi-lo)) for f,v in line],fill='#ffc179',width=2)
    canvas.save(QA/'graphs.png')


if __name__=='__main__':
    board()
    speed = inertia()
    series = analyze()
    graph(series)
    report = dict(speed=speed, nearest=camera['nearest_sample_m'], peak_pan=camera['peak_pan'],
                  exits=camera['unexpected_exits'], clearance=min(r['clearance_m'] for r in series),
                  terminal=series[-1], zero=[r['frame'] for r in series[-61:] if not r['total']])
    save('summary.json',report)
    print(report)
