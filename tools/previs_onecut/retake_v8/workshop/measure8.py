"""何が近く、どこを追うか。可視メッシュと実カメラを使う二枚の比較検査。"""
from math import pi
import cv2
import numpy as np
from library8 import ASSETS, OUT, ref, load
from blocking8 import ease


def luma(image):
    return cv2.cvtColor(image.astype('f'),cv2.COLOR_BGR2GRAY)


def texture(y):
    # 画素粒子を拾いにくい中域の差分。高域を増やすこと自体は目的としない。
    a = cv2.GaussianBlur(y,(0,0),.68)
    b = cv2.GaussianBlur(y,(0,0),1.87)
    c = cv2.GaussianBlur(y,(0,0),5.13)
    return cv2.absdiff(a,b),cv2.absdiff(b,c)


def sample_fields(layers, mask):
    y,high,mid = (x[mask] for x in layers)
    p10,p50,p90 = np.percentile(y,(10,50,90))
    return dict(Y=float(y.mean()),span=float(p90-p10),median=float(p50),
                detail=float(high.mean()),shape=float(mid.mean()),
                ratio=float(high.mean()/(mid.mean()+.25)))


def coc(z, c):
    return np.abs(1./z-1./c['focus_m'])*c['lens_mm']**2*1280./(36000.*c['fstop'])


def room(f, before, after, row, previous=None):
    # 空間の対応は可視三角形と旧カメラから求める。画像の追跡結果で置換しない。
    root = OUT/'visibility'
    names = load(root/'labels.json')['labels']
    with np.load(root/f'{f:04}.npz',allow_pickle=False) as a:
        label,z,flow = a['label'],a['mm'],a['flow']
    older = load(ref(f)/f'frames/{f:04}.json')
    cameras = (older['camera'],row['camera'])
    groups = np.flatnonzero(np.bincount(label.ravel())>=120)
    old,now = luma(before),luma(after)
    images = ((old,*texture(old)),(now,*texture(now)))
    moved = flow[:,:,0]!=32767
    if previous is not None:
        # 同じ三角形の点へ戻し、材質・照明差の一コマ変化だけを抽出する。
        y,x = np.indices(z.shape,dtype='f')
        grid = np.stack([x,y],axis=-1)+flow.astype('f')/32.
        transported = cv2.remap(previous,grid,None,cv2.INTER_LINEAR)
        flicker = np.abs(now-old-transported)
    report = {}
    for i in groups[groups>0]:
        size = 1 if names[i]=='pencil' else 5
        inside = cv2.erode((label==i).astype('u1'),np.ones((size,size),'u1'))>0
        if inside.sum()<80:
            continue
        distance = z[inside].astype('f')/1000.
        item = dict(count=int(len(distance)),depth=float(np.median(distance)))
        for key,layer,c in zip(('before','after'),images,cameras,strict=True):
            score = sample_fields(layer,inside)
            score['coc'] = float(np.median(coc(distance,c)))
            item[key] = score
        valid = inside&moved
        if int(valid.sum())>64:
            flow_px = flow[valid].astype('f')/32.
            item['pixels_per_frame'] = float(np.median(np.linalg.norm(flow_px,axis=1)))
            if previous is not None:
                residual = flicker[valid]
                item['change'] = float(residual.mean())
                item['change_p95'] = float(np.percentile(residual,95))
        report[names[i]] = item
    return report,now-old


def wire_points(f, row):
    # 第1段の斜材とリングを避けた縦材で前面と奥を比較。半径と断面の時間変化は
    # v3/erection.pyのSTATIONS[0]とscaffoldと同じものを使う。
    r = row['lift8']
    c = row['camera']
    axis = np.asarray(r['axis'])
    foot = np.asarray(r['origin'])
    w,x,y,z = load(ASSETS/'v4_retake_assets/scene04/stage01/room.json')['orbit']
    assert x==y==0.
    across = np.array([1.-2.*z*z,2.*z*w,0.])
    aft = np.cross(axis,across)
    angle = np.radians(row['launch']['degrees'])
    k = f+87
    thickness = min(.001+.999*ease(k,539.,565.),.001+.432*np.tan(angle))
    camera = np.asarray(c['position_m'])
    focal = 640.*c['projection'][0][0]
    view = np.linalg.inv(c['camera_world'])
    steps = np.concatenate([np.arange(a,b,.22) for a,b in
                            ((12.,15.),(17.,21.),(23.,28.),(30.,34.))])
    axis_pts = foot+row['launch']['scale']*steps[:,None]*axis
    values = dict(near=[],far=[])
    ribs = []
    for i in range(12):
        t = i*pi/6
        unit = np.cos(t)*across+np.sin(t)*thickness*aft
        p = axis_pts+unit*6.59*row['launch']['scale']
        x,y,z = (p@view[:3,:3].T+view[:3,3]).T
        uv = np.stack([640.-focal*x/z,360.+focal*y/z],axis=-1)
        ribs.append(uv)
        direction = (camera-axis_pts)@unit/np.linalg.norm(camera-axis_pts,axis=1)
        for side,sign in (('near',1.),('far',-1.)):
            selected = sign*direction>.39
            if np.any(selected):
                values[side].append(uv[selected])
    # 起き上がる直前は前面と奥面が重なる。左右の最も外に出た縦材と紙で読む。
    a,b = r['planes']['section'],r['planes']['foot']
    normal = np.array([b['y']-a['y'],a['x']-b['x']])
    normal /= np.linalg.norm(normal)
    ribs = np.stack(ribs)
    edges = []
    for direction in (normal,-normal):
        pick = np.argmax(ribs@direction,axis=0)
        edges.append((ribs[pick,np.arange(len(steps))],direction))
    return {name:np.vstack(parts) for name,parts in values.items() if parts},edges


def wire(f, before, after, row):
    points,edges = wire_points(f,row)
    r = row['lift8']
    q = r['planes']['foot']
    y,x = np.ogrid[:720,:1280]
    core = ((x-q['x'])/46.)**2+((y-q['y']-11.)/26.)**2
    area = (core<1.)&(core>.19)&(y>q['y']+3.)
    result = {}
    for key,image in (('before',before),('after',after)):
        tone = luma(image)
        surface = cv2.dilate(tone,np.ones((3,3),'u1'))
        item = dict(base=float(np.median(tone[area])))
        for side,uv in points.items():
            xy = (uv[:,None,:]-.5).astype('f')
            samples = cv2.remap(surface,xy,None,cv2.INTER_LINEAR)
            item[side] = float(np.median(samples))
        contrast = []
        for uv,direction in edges:
            xy = (uv[:,None,:]-.5).astype('f')
            crest = cv2.remap(surface,xy,None,cv2.INTER_LINEAR)
            off = (uv[:,None,:]-.5+np.arange(4.,9.)[None,:,None]*direction).astype('f')
            flank = cv2.remap(tone,off,None,cv2.INTER_LINEAR)
            contrast.extend(crest.ravel()-np.median(flank,axis=1))
        item['rim_contrast'] = float(np.median(contrast))
        if 'near' in item and 'far' in item:
            item['separation'] = item['near']-item['far']
        result[key] = item
    return result
