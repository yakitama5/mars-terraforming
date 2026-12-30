"""V7 の体積雲と波の補正にだけ、新しい遠側の錯乱円を適用する。

Cycles の原画にはレンズによる被写界深度と動きが既に入っている。窓の外の
再露光差分を同じ入射瞳で積分し、手前の反射や粒子をフィルタに通さない。
"""
from contextlib import contextmanager
import math
import sys

import cv2
import numpy as np
from library8 import BASE, NEGATIVE, ref, load, sha

sys.path[:0] = [str(BASE/'retake_v6/master'),str(BASE/'retake_v7/finish'),str(BASE/'retake_v7')]
import negative
import stock
import response
from ocean import cloth


def kernel(c, old):
    def diameter(camera):
        return camera['lens_mm']**2 * 1280./(1000.*camera['sensor_mm']) / (
            camera['focus_m']*camera['fstop'])
    d, prev = diameter(c), diameter(old)
    r = .5 * math.sqrt(max(0.,d*d-prev*prev))
    if r<=.5:
        return None
    side = math.ceil(r)
    # 円と画素の交わりを16×16分割で積分。半径が整数を跨いだ時も連続する。
    u = np.arange(-side,side+1)[:,None]+(np.arange(16)+.5)/16.-.5
    q = u.ravel()**2
    size = 2*side+1
    w = (q[:,None]+q[None,:]<=r*r).reshape(size,16,size,16).sum(axis=(1,3))
    return (w/w.sum()).astype('f')


class Window:
    def __init__(self, f, current, previous, mask, meta):
        assert current['camera_world']==previous['camera_world']
        assert current['projection']==previous['projection']
        self.kernel = kernel(current,previous)
        self.f, self.meta = f, meta
        self.frame = (255.-mask['evaluated'].astype('f'))/255.
        self.scope = self.frame[:,:,None]
        self.transmission = None
        self.measures = dict(kernel=None if self.kernel is None else len(self.kernel))
        if self.kernel is not None:
            self.transmission = self.scope/np.maximum(.15,self.blur(self.frame)[:,:,None])
        self.original = stock.skyplate.model

    def blur(self, value):
        return cv2.filter2D(value,-1,self.kernel,borderType=cv2.BORDER_REPLICATE)

    def project(self, raw, original, changed, tag):
        # 雲で月光が減る割合と、散乱して届く光量を分離する。受光前の光で割ることで
        # 月の明部・窓枠の境界の負の縁を避ける。入射先は現フレームの幾何開口に限定。
        delta = (changed-original)*self.scope
        limited = self.blur(np.minimum(delta,0.)) / np.maximum(
            .00012,self.blur(original*self.scope))
        incoming = self.blur(np.maximum(delta,0.))*self.transmission
        transmitted = raw*self.scope*np.clip(limited,-1.,0.)
        result = np.maximum(0.,raw+incoming+transmitted)
        protected = int(np.any((result!=raw)&(self.scope==0.),axis=2).sum())
        assert protected==0,(self.f,tag,protected)
        self.measures[tag] = dict(protected=protected, incoming=float(incoming.max()),
                                  removed=float(-transmitted.min()))
        return result

    def sky(self, lin, y, s, f, log, actor):
        assert s==4 and f==self.f
        if self.kernel is None:
            return self.original(lin,y,s,f,log,actor)
        p = ref(f)/f'frames/{f:04}.png'
        assert sha(p)==load(p.with_suffix('.json'))['sha256']
        src = stock.LIGHT[cv2.cvtColor(cv2.imread(str(p)),cv2.COLOR_BGR2RGB)]
        changed, guard = self.original(src,src@stock.kit.LUMA,s,f,log,actor)
        return self.project(lin,src,changed,'sky'),self.blur(guard)

    @contextmanager
    def negative(self):
        # 既存の現像器の他の設定・処理順・乱数種をそのまま使う。1プロセス1コマ。
        try:
            stock.skyplate.model = self.sky
            yield
        finally:
            stock.skyplate.model = self.original

    def sea(self, bgr):
        if self.f>244:
            return bgr
        assert sha(BASE/self.meta['waves'])==self.meta['waves_sha']
        if self.kernel is None:
            return cloth.apply(bgr,4,self.f)
        key = 'negative' if 'negative' in self.meta else 'origin'
        p = BASE/self.meta[key]
        assert sha(p)==self.meta[key+'_sha']
        src = cv2.imread(str(p))
        final = cloth.apply(src,4,self.f)
        result = self.project(stock.LIGHT[bgr],stock.LIGHT[src],stock.LIGHT[final],'sea')
        display = np.where(result<=.0031308,result*12.92,1.055*(result**(1./2.4))-.055)
        out = np.rint(np.clip(display,0.,1.)*255.).astype('uint8')
        assert np.array_equal(out[self.frame==0.],bgr[self.frame==0.])
        assert not np.any((out==255)&(bgr<255))
        return out


def develop(folder, f, row, previous, g, meta):
    raw, check = negative.select_plate(4,f,{4:(folder,f,f)},False)
    record = dict(raw=check['input_hash'],receipt=check['receipt'],seconds=check['seconds'])
    if f<=248:
        mask = negative.foreground(check['input'],f)
        prior_mask = negative.foreground(ref(f)/f'frames/{f:04}.png',f)
        assert np.array_equal(mask['evaluated'],prior_mask['evaluated']),f
        window = Window(f,row['camera'],previous['camera'],mask,meta)
        with window.negative():
            color = stock.finish(raw,4,f,actor=mask)
        color = window.sea(color)
        record['window'] = window.measures
    else:
        color = stock.finish(raw,4,f)
    return response.transform(color,g),record


def verify_v7(f):
    # 元の光学と素材を与えた時、既存の上映用原画を画素単位で再現できること。
    g = f+1384
    meta = load(NEGATIVE.parent/f'log/{g:04}.json')
    old = load(ref(f)/f'frames/{f:04}.json')
    if 488<=f<=502:
        from blocking8 import ease
        raw, _ = negative.select_plate(4,f,{4:(ref(f),f,f)},False)
        color = stock.finish(raw,4,f)
        w = ease(g,1871,1887)
        path = BASE/meta['origin']
        assert sha(path)==meta['origin_sha']
        color = cv2.addWeighted(cv2.imread(str(path)),1.-w,color,w,0.)
        image = response.transform(color,g)
    else:
        image,_ = develop(ref(f),f,old,old,g,meta)
    target = NEGATIVE/f'{g:04}.png'
    assert sha(target)==meta['source']
    assert np.array_equal(image,cv2.imread(str(target))),g
    return dict(F=f,G=g,source=meta['source'],difference=0)
