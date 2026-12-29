"""母機直下の燃焼と原板のせん断層が重なる光路。背景側の炎の色を残す。"""
import numpy as np
import ascent,stock

def smooth(x):
    v=np.clip(x,0.,1.)
    return v*v*(3.-2.*v)

def combine(plate,rays,rise):
    # 離床直後、台座の水蒸気があるうちは新しい火炎だけを使う。
    free=ascent.smooth(rise,8.,39.)
    if free<=0.:return rays
    rgb=stock.LIGHT[plate[:,:,::-1]]
    r,g,b=rgb.transpose(2,0,1)
    # 既に機体と共に描画した炎と、追加の体積が両方ある場所でのみ重複を解消。
    signal=rays[:,:,6]
    # 原板の白熱部では、冷たいせん断層も噴流の一部。発光だけを被覆の
    # 指標にすると、同じ層を原板の手前でもう一度吸収して暗点になる。
    # 光路で失った割合から蒸気の寄与を引き、発光で未検出の分を補う。
    crown=smooth((g-.126)/.598)
    absorbed=np.clip(1.-rays[:,:,3]-rays[:,:,7],0.,1.)
    lit=smooth(signal*6.8)
    overlap=(lit+(1.-lit)*absorbed)*smooth((r-.047)*2.7)
    warm=smooth(5.*(r-b)+.75*g)
    existing=overlap*warm
    # 渦で遮られた箇所の橙色と、芯付近でほぼ白熱した筋との違いを残す。
    buried=(1.-.86*existing)*.35
    weight=(.48+.52*existing)*(.387+1.06*crown)
    strength=1.+free*(weight-1.)
    # 全画面を覆う蒸気は別の体積なので、透過率は真空の噴流と混ぜない。
    jet=np.clip(1.-rays[:,:,7]*1.5,0.,1.)
    radiant=rays.copy()
    radiant[:,:,:3]*=(1.+jet*(strength-1.))[:,:,None]
    retain=free*existing*jet*(.623-.139*crown)
    radiant[:,:,3]+=(1.-rays[:,:,3])*retain
    radiant[:,:,6]*=1.-free*(.787-.086*crown-buried)
    return radiant
