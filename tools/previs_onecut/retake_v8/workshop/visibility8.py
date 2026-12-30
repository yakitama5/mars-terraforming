"""書斎のGごとの可視面・距離・前コマとの対応を検査用に作る。本編の画素へは使わない。"""
import ctypes
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import BASE, OUT, ASSETS, ENTRY, EXIT, ref, load, write
from lens_probe import inspect_rig, np, head, pose, skin_bounce, fingers, soft_light
from desk_check import faces

LABELS = ('unused','face','hair','left','right','sleeve','body','ruler','pencil','paper',
          'wood','books','lamp','models','dial','scale')
ENGINE = ASSETS/'v6_retake_assets/rest81/surface.dylib'


def raster(screen, triangles):
    # V6の手の実測にも使った透視補正つき三角形検査。単位はm。
    fn = ctypes.CDLL(str(ENGINE)).surfaces
    i = ctypes.c_int
    array = lambda dtype:np.ctypeslib.ndpointer(dtype=dtype,flags='C_CONTIGUOUS')
    a,b = array(np.float32),array(np.int32)
    fn.argtypes = [i,i,i,i,a,b,a,b,a]
    fn.restype = i
    z = np.empty((720,1280),'f')
    hit = np.empty(z.shape,'i')
    bary = np.empty((*z.shape,3),'f')
    assert np.isfinite(screen).all()
    assert not fn(1280,720,len(screen),len(triangles),screen,triangles,z,hit,bary)
    return z,hit,bary


def pixels(camera, world):
    view = np.linalg.inv(camera['camera_world'])
    p = 640.*camera['projection'][0][0]
    x,y,z = (world@view[:3,:3].T+view[:3,3]).T
    factor = p/np.maximum(-z,.001)
    return np.stack((640.+x*factor,360.-y*factor,-z),axis=-1).astype('f')


def body_tags(env, mesh):
    head = fingers.read(mesh,'Portrait head')>.75
    hair = fingers.read(mesh,'S04_HairZone')>.5
    sleeve = fingers.read(mesh,'Cuff weave')>.8
    hand = fingers.read(mesh,'K40 skin')>.84
    left = np.char.startswith(env.tag,'L_')
    right = np.char.startswith(env.tag,'R_')
    labels = np.full(len(mesh.vertices),6,'u1')
    labels[sleeve] = 5
    labels[left&hand] = 3
    labels[right&hand] = 4
    labels[head&hair] = 2
    labels[head&~hair] = 1
    return labels


def track(z, label, triangles, hit, weights, last):
    # 各点を現在の面の重心座標から前コマの同じ頂点へ戻す。前で別の物体と
    # 重なる点と斜面の奥で急に見えた点は差分の計測から除く。
    result = np.full((720,1280,2),32767,'i2')
    if last is None:
        return result
    source, depth, prior, camera = last
    y,x = np.nonzero(label>0)
    indices = triangles[hit[y,x]]
    back = np.einsum('ijk,ij->ik',source[indices],weights[y,x])
    q = pixels(camera,back)
    xx,yy = np.floor(q[:,:2]).astype(int).T
    valid = (xx>=0)&(xx<1280)&(yy>=0)&(yy<720)
    xx = xx.clip(0,1279)
    yy = yy.clip(0,719)
    valid &= prior[yy,xx]==label[y,x]
    valid &= np.abs(depth[yy,xx]-q[:,2])<.003
    move = q[:,:2]-np.stack([x+.5,y+.5],axis=-1)
    valid &= np.abs(move).max(axis=1)<200.
    result[y[valid],x[valid]] = np.rint(move[valid]*32.).astype('i2')
    return result


def visible(env):
    shot = env.shot
    head.install(shot)
    pose.apply(shot)
    skin_bounce.install(shot)
    soft_light.install(shot)
    env.at(125)
    objects = shot.sc.objects
    tools = fingers.subjects(env.sc)
    dynamic = [('body',env.body,0),('pen',tools['pen'],8),('rule',tools['rule'],7)]
    fixed = [('paper',objects['WS_Blueprint_Sheet'],9),('wood',objects['WS_Desk_Top'],10)]
    for o in objects:
        if o.type!='MESH' or o.hide_render or o.name not in shot.office.objects:
            continue
        parent = o.parent.name if o.parent else ''
        if parent.startswith('WS_Shelf_Rocket'):
            fixed.append(('models',o,13))
        if parent=='WS_Desk_Books':
            fixed.append(('books',o,11))
        if parent=='WS_Bankers_Lamp':
            fixed.append(('lamp',o,12))
        if parent=='WS_Forma_SlideRule':
            fixed.append(('scale',o,15))
        if parent=='WS_Forma_CompassCase' or o.name in ('WS_Compass_Dial','WS_Compass_Needle'):
            fixed.append(('dial',o,14))

    def collect(entries,digests):
        offset = 0
        pts,tri,label = [],[],[]
        for name,ob,tag in entries:
            evaluated = ob.evaluated_get(shot.office.depsgraph)
            m = np.array(evaluated.matrix_world)
            mesh = evaluated.data
            raw = fingers.read(mesh,'position')
            if name in digests:
                assert hashlib.sha256(raw.tobytes()+m.tobytes()).hexdigest()==digests[name]
            pts.append(raw@m[:3,:3].T+m[:3,3])
            tri.append(faces(mesh)+offset)
            label.append(np.full(len(raw),tag,'u1') if tag else body_tags(env,mesh))
            offset += len(raw)
        return np.vstack(pts),np.vstack(tri),np.concatenate(label)

    still, idle, palette = collect(fixed,{})
    dest = OUT/'visibility'
    dest.mkdir(exist_ok=True)
    log = dict(labels=LABELS,fixtures=[o.name for _,o,_ in fixed],frames=[])
    last = None
    for f in range(ENTRY,EXIT+1):
        env.at(f)
        row = load(ref(f)/f'frames/{f:04}.json')
        c = row['camera']
        moves,faces_now,ids = collect(dynamic,row['knuckle40']['sha256'])
        points = np.vstack((still,moves))
        triangles = np.vstack((idle,faces_now+len(still)))
        tags = np.concatenate((palette,ids))
        z,t,bary = raster(pixels(c,points),triangles)
        label = np.zeros(z.shape,'u1')
        inside = t>=0
        corner = bary[inside].argmax(axis=1)
        label[inside] = tags[triangles[t[inside],corner]]
        flow = track(z,label,triangles,t,bary,last)
        last = points,z,label,c
        fields = np.rint(np.minimum(z,65.)*1000.).astype('u2')
        fields[~inside] = 0
        np.savez_compressed(dest/f'{f:04}.npz',label=label,mm=fields,flow=flow)
        log['frames'].append(dict(F=f,pixels=np.bincount(label.ravel(),minlength=len(LABELS)).tolist(),
                                  linked=int((flow[:,:,0]!=32767).sum())))
        if f%30==0:
            print('PROGRESS 投影',f,log['frames'][-1],flush=True)
    write(dest/'labels.json',log)


if __name__=='__main__':
    inspect_rig.OUT = OUT
    inspect_rig.assemble(visible)
