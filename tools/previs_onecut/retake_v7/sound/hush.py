"""視界の遮蔽率と低域の残響を別々に扱う。波形は48 kHz、煙は各コマの露光平均。"""
import json
import numpy as np

from clock7 import OUT, HEAD, RATE, FRAMES, SAMPLES, SMOKE

TAKE = 'Key05'


def coverage(take):
    home = OUT/'vapour'/take
    stats = json.loads((home/'summary.json').read_text())
    frames = np.arange(SMOKE[0]+1, SMOKE[1])
    rows = [json.loads((home/f'{f:04}.json').read_text()) for f in frames]
    assert all(r['G']==HEAD[4]+f and r['F']==f and r['width']==1280 for f,r in zip(frames,rows))
    mean = np.array(stats['alpha'])
    assert np.array_equal(mean,[r['mean'] for r in rows]) and np.min(np.diff(mean))>=-.0003
    assert mean[0]==0 and mean[-1]>.999
    base = np.maximum.accumulate([r['bottom'] for r in rows])
    assert base[0]==0 and base[-1]>.999
    return frames,mean,base


def envelope(frame,take):
    frames,mean,base = coverage(take)
    # 噴流の手前まで煙が届いたら高域が落ちる。低域は画面の遮蔽からさらに数コマ遅れて退く。
    alpha = np.interp(frame,frames,mean)
    floor = np.interp(frame,frames,base)
    arc = np.clip((frame-314.)/(FRAMES[4]+1.-314.),0,1)
    phase = .43*floor + .39*alpha + .18*arc
    hz = 20500.*(73./20500.)**phase
    residual = .42*np.interp(frame-1.5,frames,mean) + .58*arc
    gain = np.cos(.5*np.pi*residual)**1.95
    return hz,gain


def render(block,take):
    u = SAMPLES
    assert block.shape==(46*u,2)
    first = FRAMES[4]-45
    frame = first + np.arange(len(block))/u
    hz,gain = envelope(frame,take)
    assert np.all(np.diff(gain)<=1.e-8) and np.all(np.diff(hz)<=1.e-8)
    assert gain[0]==1. and gain[-1]<1.e-7
    filtered = block.copy()
    alpha = (1.-np.exp(-2.*np.pi*hz/RATE)).tolist()
    for ch in range(2):
        a = b = float(block[0,ch])
        for i,(k,v) in enumerate(zip(alpha,block[:,ch].tolist())):
            a += k*(v-a)
            b += k*(a-b)
            filtered[i,ch] = b
    # 先頭の暖機区間を滑らかに原音と混ぜる。末尾の無音から先は月面の原音を使う。
    weight = np.sin(np.clip((frame-312.)/6.,0,1)*np.pi*.5)**2
    tail = block*(1.-weight[:,None])+filtered*weight[:,None]
    knots = [dict(G=int(f)+HEAD[4],hz=round(float(h),2),gain=round(float(a),7))
             for f,h,a in zip(frame[::u],hz[::u],gain[::u])]
    return tail*gain[:,None],dict(smoke=take,profile=knots)
