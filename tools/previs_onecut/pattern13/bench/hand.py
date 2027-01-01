"""ガラスを扱う手。関節中心と肉付きを mm で指定し、皮膚を一枚の曲面として張る。"""
import math
from itertools import product

import bpy
import numpy as np
from mathutils import Vector

import craft as c
import stage as s

# 各列は (x, y, z, 皮膚までの半径)。末節→DIP→PIP→MCP。
# 親指だけは末節→IP→MCP→手根中手関節。基準座標はつまんだレンズの中心。
PINCH = {
    'index': ((4.,-.2,46.873,7.95),(20.6,1.2,47.82,7.91),(43.7,4.9,43.61,9.03),(68.,8.7,22.,10.58)),
    'middle': ((22.,19.8,24.7,7.9),(34.,24.,34.9,8.11),(54.,25.4,35.,9.4),(75.,21.9,9.8,10.66)),
    'ring': ((54.7,26.2,-6.8,7.55),(48.1,37.6,3.4,7.39),(65.,41.1,14.,8.48),(84.,30.,-6.9,10.1)),
    'little': ((61.,20.7,-29.1,6.38),(59.,33.8,-21.5,6.43),(72.,45.8,-12.,7.41),(91.,35.1,-24.4,8.72)),
    'thumb': ((4.9,-.76,-48.428,9.58),(27.1,-2.4,-48.78,10.41),(51.9,-1.8,-55.,11.2),(85.2,8.1,-59.,16.1)),
}
NAILS = {'index': (0.,-.46,1.), 'middle': (-1.,-.3,.0), 'ring': (-1.,-.47,.0),
         'little':(-1.,-.39,.0), 'thumb': (0.,-1.,-.26)}
WRIST = (121.,44.,-63.)
PALM = (
    ((66.,11.,21.,10.),(91.,11.,-14.,16.),(120.,26.,-50.,18.)),
    ((77.,20.,8.,10.),(101.,20.,-20.,16.),(120.,39.,-60.,20.)),
    ((85.,31.,-7.,11.),(104.,33.,-27.,15.),(122.,49.,-69.,18.)),
    ((91.,36.,-23.,10.),(108.,40.,-38.,15.),(122.,59.,-75.,13.5)),
    ((66.,5.,-52.,11.),(92.,3.,-42.,15.),(112.,16.,-59.,19.)),
    ((58.,3.,-55.,10.),(76.,4.,-42.,10.),(81.,7.,-23.,11.)),
    ((118.,25.,-48.,18.),(132.,56.,-68.,17.3)),
    ((119.,40.,-64.,19.),(132.,70.,-77.,18.)),
    ((119.,55.,-74.,16.5),(132.,82.,-88.,15.)),
)
UNIT = .001


class SkinField:
    """球と先細カプセルの符号付き距離。指間の股をつなぎ、爪は表面で位置決め。"""

    def __init__(self, chains, step):
        points = np.asarray([p for chain in chains for p in chain], dtype='f')
        lower = (points[:,:3]-points[:,3:]-9.).min(axis=0)
        upper = (points[:,:3]+points[:,3:]+9.).max(axis=0)
        self.step, self.lower = step, lower
        count = np.ceil((upper-lower)/step).astype('i')+2
        self.d = np.full(count,100.,dtype='f')
        self.axes = [np.arange(n,dtype='f')*step+x for x,n in zip(lower,count)]
        self.chains = chains

    def capsule(self, a, b, blend, joint=0):
        reach = max(a[3],b[3])+blend+1.5
        block = tuple(slice(max(0,int((min(x,y)-reach-off)/self.step)),
                            int((max(x,y)+reach-off)/self.step)+2)
                      for x,y,off in zip(a[:3],b[:3],self.lower))
        raw = self.d[block]
        pos = np.ix_(*[axis[cut] for axis,cut in zip(self.axes,block)])
        delta = np.array(b[:3],dtype='f')-a[:3]
        p = [coord-v for coord,v in zip(pos,a[:3])]
        length = float(np.linalg.norm(delta))
        t = np.clip(sum(x*v for x,v in zip(p,delta))/length**2,0.,1.).astype('f')
        radius = a[3]+(b[3]-a[3])*t
        if joint:
            # 指腹を膨らませ、関節方向の短いしわと節の張りを刻む。
            radius += (.27 if joint==1 else -.54)*np.sin(math.pi*t)
            for q in ([1.] if joint==1 else [0.,1.]):
                u = (t-q)*length
                radius += .315*np.exp(-(u/3.64)**2)
                radius -= .425*np.exp(-((np.abs(u)-1.68)/.59)**2)
                radius -= .216*np.exp(-((np.abs(u)-3.15)/.46)**2)
        dist = np.sqrt(sum((x-t*v)**2 for x,v in zip(p,delta))) - radius
        # 共通始点付近の処理で二重に膨らまないよう、二つの面の間だけ滑らかにする。
        weight = np.maximum(0., blend-np.abs(raw-dist))
        self.d[block] = np.minimum(raw,dist) - weight*weight/(4.*blend)

    def sample(self, xyz):
        uvw = (xyz-self.lower)/self.step
        idx = np.clip(np.floor(uvw).astype('i'), 0, np.array(self.d.shape)-2)
        t = uvw-idx
        return sum(self.d[tuple((idx+off).T)] * np.prod(np.where(off,t,1.-t),axis=1)
                   for off in product((0,1),repeat=3))

    def surface(self):
        """各交差セルに稜線の平均交点を1つ作り、符号が変わる辺の周囲に四角形を張る。"""
        dist, step = self.d, self.step
        neg = dist < 0.
        mixed = np.zeros(tuple(v-1 for v in neg.shape),dtype=bool)
        base = neg[:-1,:-1,:-1]
        for off in product((0,1),repeat=3):
            mixed |= base != neg[tuple(slice(k, None if k else -1) for k in off)]
        cells = np.column_stack(np.where(mixed)).astype('i')
        ids = np.zeros(mixed.shape,dtype='i')
        ids[tuple(cells.T)] = np.arange(len(cells),dtype='i')
        mass = np.zeros((len(cells),3), dtype='f')
        count = np.zeros(len(cells), dtype='i')
        faces = []
        eye = np.eye(3,dtype='i')
        for i in range(3):
            axis, a, b = eye[i],eye[(i+1)%3],eye[(i+2)%3]
            for off in (0,a,b,a+b):
                p = cells+off
                d1 = dist[tuple(p.T)]
                d2 = dist[tuple((p+axis).T)]
                cut = (d1<0.) != (d2<0.)
                fraction = d1[cut]/(d1[cut]-d2[cut])
                mass[cut] += off + fraction[:,None]*axis
                count[cut] += 1
            d1, d2 = neg[tuple(cells.T)], neg[tuple((cells+axis).T)]
            q = cells[d1!=d2]
            loop = np.stack([ids[tuple((q-corner).T)] for corner in (0,a,a+b,b)],axis=1)
            reverse = ~neg[tuple(q.T)]
            loop[reverse] = loop[reverse,::-1]
            faces.append(loop)
        verts = self.lower + (cells + mass/count[:,None])*step
        return verts, np.vstack(faces)


def skin_material():
    """指紋に近い細い皮溝、色素と関節付近の赤み。"""
    m, bs, p = s.pigment("Artisan • warm skin", rough=.53)
    broad = s.noise(m,p,87.,4.,.558,.18)
    freckles = s.noise(m,p,544.,4.,.626,.341)
    pores = s.noise(m,p,2816.,2.,.52,.272)
    pigment = s.mathnode(m, 'MULTIPLY_ADD', broad,.643, s.mathnode(m,'MULTIPLY',freckles,.352))
    tone = s.ramp(m,pigment,[(.219,(.086,.025,.012)),(.37,(.273,.097,.048)),
                             (.515,(.421,.181,.096)),(.616,(.476,.236,.149)),(.79,(.29,.124,.063))])
    spots = s.ramp(m,freckles,[(.0,(.34,)*3),(.24,(.58,)*3),(.334,(1.,)*3),(1.,(1.,)*3)])
    fold = s.node(m, 'Attribute', attribute_name="Fold").outputs["Fac"]
    hue = s.vec(m, 'MULTIPLY', tone, spots)
    pigment = s.mathnode(m,'MULTIPLY_ADD', fold, -.352, .94)
    s.feed(m, bs, 'Base Color',s.vec(m,'MULTIPLY',hue,pigment))
    s.feed(m, bs, 'Roughness',s.mathnode(m,'MULTIPLY_ADD',pores,.183,.39))
    s.feed(m, bs, 'Specular IOR Level',.284)
    s.feed(m, bs, 'Subsurface Weight',.183)
    s.feed(m, bs, 'Subsurface Scale',.00166)
    s.feed(m, bs, 'Subsurface Radius',(1.,.373,.206))
    grooves = s.grain_cell(m,s.vec(m,'MULTIPLY',p,(.53,.876,1.16)),1167.)
    s.bump(m,bs,s.mathnode(m,'MULTIPLY_ADD',pores,.56,grooves), .000176,.471)
    return m


def nail_material():
    m, bs, p = s.pigment("Fingernail • translucent keratin",(.336,.153,.109),rough=.473)
    n = s.noise(m,p,641.,4.,.562,.12)
    s.feed(m,bs,'Coat Weight',.228)
    s.feed(m,bs,'Coat Roughness',.249)
    s.feed(m,bs,'Subsurface Weight',.157)
    s.feed(m,bs,'Subsurface Scale',.00053)
    s.bump(m,bs,n,.000031,.36)
    return m


def nail(field, root, mat, name, finger, dorsal):
    """爪床を末節皮膚に沿って射影。端では甘皮に潜らせる。"""
    direction = Vector(finger[1][:3])-Vector(finger[0][:3])
    direction.normalize()
    across = direction.cross(Vector(dorsal)).normalized()
    normal = np.array(across.cross(direction).normalized())
    centre = np.array(finger[0][:3])
    radius = finger[0][3]
    t,u = np.mgrid[0:1:33j,-1:1:25j]
    x = radius*(-.58+.217*u**4+t*(1.74-.616*u**4))
    y = radius*.71*u*(.943-.166*t-.087*(2.*t-1.)**4)
    points = centre + x.ravel()[:,None]*np.array(direction)+y.ravel()[:,None]*np.array(across)
    low,high = np.zeros((points.shape[0],1)), np.full((points.shape[0],1),radius*1.19)
    for _ in range(12):
        mid = .5*(low+high)
        inside = field.sample(points+normal*mid)<0.
        low[inside] = mid[inside]
        high[~inside] = mid[~inside]
    offset = .154+.049*np.cos(3.86*u)-.41*t**15-.372*u**12+.051*(1.-t)**16
    surface = points+normal*(mid+offset.ravel()[:,None])
    # 四辺のごく薄い巻き込み。
    # 列が指に沿い行が幅方向。列×行は内向きなので行を反転して、
    # 爪床の法線を外へ、厚みを皮膚側へ向ける。
    coords = surface.reshape(33,25,3).transpose((1,0,2))[::-1]*UNIT
    n = s.grid(name + " • nail",coords,mat,parent=root)
    n.data.update()
    middle=n.data.polygons[12*32+16]
    if np.dot(np.asarray(middle.normal),normal)<=0.:
        raise ValueError(f"{name} の爪床の向き")
    skin = n.modifiers.new('Free edge','SOLIDIFY')
    skin.thickness = .00036
    skin.offset = -1.
    return n


def crease(verts, fingers):
    # 曲げた関節に束になった皮膚のしわ。橈側へ向かうと溝が斜めに寄る。
    folds = np.zeros(len(verts),dtype='f')
    for chain in fingers.values():
        for j in (1,2):
            pivot = np.asarray(chain[j][:3])
            direction = np.asarray(chain[j+1][:3])-chain[j-1][:3]
            direction /= np.linalg.norm(direction)
            r = chain[j][3]
            delta = verts-pivot
            mask = np.sum(delta*delta, axis=1) < (r+3.8)**2
            d = delta[mask]
            along = d @ direction
            ray = d-along[:,None]*direction
            norm = np.linalg.norm(ray, axis=1)
            width = np.exp(-((norm-r)/2.39)**2)
            warp = .569*np.sin(.417*d[:,0]+.397*d[:,2]+.483*j)+.092*d[:,1]
            q = along+warp
            band = np.exp(-((q+.33)/.57)**2)+.664*np.exp(-((q-2.08)/.568)**2)
            band += .52*np.exp(-((q+2.51)/.48)**2)+.269*np.exp(-((q-3.99)/.612)**2)
            depth = (.58*band-.305*np.cos(.82*q)*np.exp(-.027*q**2))*width
            verts[mask] -= ray*(depth / np.maximum(.1,norm))[:,None]
            folds[mask] += band*width
    return folds


def build_hand(root, draft=True, fingers=PINCH, palm=PALM, nails=NAILS, skin=None):
    """手根と5指の位置から握り手を作る。皮膚は指先から袖の中まで連続。"""
    field = SkinField([*fingers.values(), *palm], 1.04 if draft else .673)
    for chain in fingers.values():
        for j,(a,b) in enumerate(zip(chain,chain[1:])):
            field.capsule(a,b,.735 if j<2 else 1.44,j+1)
    for chain in palm:
        for a,b in zip(chain,chain[1:]):
            field.capsule(a,b,5.37)
    verts, faces = field.surface()
    folds = crease(verts, fingers)
    if skin is None:
        skin = skin_material()
    hand = c.mesh("Hand • fingertips to cuff", verts*UNIT,faces,skin,root,smooth=True)
    hand.data.attributes.new(name='Fold',type='FLOAT',domain='POINT').data.foreach_set('value',folds)
    polish = hand.modifiers.new("Soften knuckles",'SMOOTH')
    polish.factor = .42
    polish.iterations = 3
    nail_mat = nail_material()
    for name, finger in fingers.items():
        nail(field, root, nail_mat, name, finger, nails[name])
    return hand
