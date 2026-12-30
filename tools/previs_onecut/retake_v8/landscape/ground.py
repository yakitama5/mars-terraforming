"""再撮影した足元の投影、色の受け渡し、草先の距離。"""
from functools import lru_cache
from importlib import import_module
import sys

import cv2 as cv
import numpy as np

import plates as p
import retread

HOME = p.OUT/retread.TAPE


@lru_cache(maxsize=1)
def optics():
    # 同じAgX原画と同じカメラを使う。月と天空の再処理は差分を取る際に相殺。
    original = sys.path[:]
    try:
        sys.path[:0] = [str(p.BASE/'retake_v6/master'),str(p.BASE/'retake_v7/finish')]
        import stock, response
        # 旧現像が月の手前で読む雲もここで読み込む。同名の sweep などを別章から拾わない。
        import_module('skylight')
    finally:
        sys.path[:] = original
    return stock, response


def grade(g, image):
    stock, response = optics()
    s,f = (2,g-360) if g<=1084 else (3,g-1084)
    return response.transform(stock.finish(image,s,f),g)


def margin(g, proof):
    # 旧体積の各位置を投影し、露光中の移動と錯乱円の分だけ広げた範囲。
    from plain import speed
    boxes = np.zeros((p.H,p.W),'f')
    for item in proof['bounds']:
        center = np.array(item['matrix'])@np.array([-28.,20.,-24.,1.])
        eye,rot,_ = p.camera(g)
        distance = max(.45,min(40.,float(-(center[:3]-eye)@rot[:,2])))
        sx,sy = np.clip(.29*speed(g,distance)+6.,8.,32.)
        x,y,u,v = item['box']
        lo,hi = max(0,int(x-sx)),min(p.W,int(u+sx+1))
        top,bottom = max(0,int(y-sy)),min(p.H,int(v+sy+1))
        if hi>lo and bottom>top:
            boxes[top:bottom,lo:hi] = 1.
    return p.blur(boxes,3.6)


def distance(path):
    # plane.py で8m先の正対面を測定。Cycles のZは投影と同じ光軸方向の深さ。
    with np.load(path,allow_pickle=False) as data:
        return data['distance'].astype('f')


def restore(original,shift):
    # 黒い毛の青だけが下限に達したとき、赤と緑に旧土煙を混ぜ戻さない。
    low = np.minimum(original,1)
    high = np.maximum(original,254)
    return np.rint(np.clip(original+shift,low,high)).astype('u1')


def clear(g, original, folder=HOME):
    path = folder/f'{g:04}.png'
    receipt = p.read(path.with_suffix('.json'))
    raw = p.record(g).with_suffix('.png')
    assert receipt['G']==g and receipt['camera']==p.sha(p.record(g))
    assert receipt['base']==p.sha(raw) and receipt['source']==p.sha(path)
    assert all(p.sha(p.HERE/name)==checksum for name,checksum in receipt['code'].items())
    note = dict(clean=receipt['source'],blades=receipt['blades'],removed=0,old_puffs=0)
    if not receipt['bounds']:
        assert receipt['source']==receipt['base'] and receipt['blades'] is None
        return original,None,note
    assert receipt['blades']==p.sha(path.with_suffix('.npz'))
    # G901 までは手前の前足が蹴り上げる前。小さなデノイズ差も元へ戻す。
    if g<=901 or g==retread.LAST:
        note.update(old_puffs=len(receipt['bounds']),old_scatter=0.)
        return original,None,note
    before = cv.imread(str(raw))
    after = cv.imread(str(path))
    assert before.shape==after.shape==original.shape
    depth = distance(path.with_suffix('.npz'))
    support = margin(g,receipt)
    # 草の乱数やデノイズで変わり得る微小な差を除く。旧散乱の増光は周辺を含めて戻す。
    delta = before.astype('f')-after
    signal = cv.cvtColor(delta,cv.COLOR_BGR2GRAY)
    warm = p.blur(signal,1.17)
    brighter = np.maximum(warm, .85*p.blur(warm,4.2))
    weight = p.ease(1.7,8.9,brighter)
    # 強い散乱を囲む透けたところも同時に戻す。輝度だけで切ると輪郭に淡い縁が残る。
    seed = p.ease(3.8,8.5,p.blur(warm,2.))
    ring = cv.dilate(seed,cv.getStructuringElement(cv.MORPH_ELLIPSE,(15,15)))
    weight = np.maximum(weight,p.ease(.12,.9,p.blur(ring,4.)))
    weight *= support*float(1.-p.ease(1157,retread.LAST,g))
    x,y,u,v = receipt['rect']
    # 部分撮影に含まれない領域から光が漏れていないこと。
    assert not np.any(weight[:max(0,y+2) if y else 0]>.001)
    slab = np.zeros_like(support)
    slab[y:v,x:u] = 1.
    assert not np.any((weight>.001)&(slab<.5))
    # 元の現像の空や他の被写体は維持し、散乱を取り去った分だけを戻す。
    replacement = np.rint(before-weight[...,None]*delta).astype('u1')
    shift = grade(g,replacement).astype('f')-grade(g,before)
    shift *= support[...,None]
    clean = restore(original,shift)
    note.update(removed=int(np.sum((weight>.15)&(warm>4.))),
                old_puffs=len(receipt['bounds']),old_scatter=float(np.max(weight*warm)))
    return clean,depth,note
