"""立ち上がった機体の実際の環と縦通材を各カメラへ投影して手前と奥を別々に測る。"""
from pathlib import Path
import cv2
import numpy as np

from library8 import OUT, BASE, load, sha
from closing8 import BEGIN, END
from measure8 import luma

HOME = OUT/'ribs'


def centerlines(f, row):
    day = 'cut8' in row
    if day:
        assert row['cut8']['G']==f
        assert 637<=636+row['cut8']['mechanical']<657
        f = END
    index = load(HOME/'index.json')
    path = HOME/f'{f:04}.npz'
    source = index['samples'][f-BEGIN]
    assert source['F']==f and source['sha256']==sha(path)
    assert index['program']==sha(Path(__file__).with_name('ribs_probe8.py'))
    assert index['source']==sha(BASE/'v3/erection.py')
    with np.load(path,allow_pickle=False) as items:
        tag,edge,width,pose = (items[k] for k in ('tag','local','width','pose'))
    assert len(tag)==len(edge)==len(width)==source['count']
    if day:
        # 次章は継手の中心線を共有し、実際の周回時刻で評価した機体の変換を使用。
        # 2・3段目はすでに収まっている。1段目の太さは変わっても中心線は動かない。
        pose = np.asarray(row['vfx']['placement_check']['vehicle'])
        active = tag[:,0]==0
        tag,edge = tag[active],edge[active]
    else:
        assert np.max(np.abs(np.subtract(pose[:3,3],row['lift8']['origin'])))<1.e-5
    camera = row['camera']
    m = np.linalg.inv(camera['camera_world'])@pose
    v = edge@m[:3,:3].T+m[:3,3]
    uv = np.array([640.,360.]) + v[:,:,:2]/v[:,:,2:]*np.array([-640.,640.])*camera['projection'][0][0]
    assert np.isfinite(uv).all() and v[:,:,2].max()<0.
    eye = np.linalg.solve(pose,np.r_[camera['position_m'],1.])[:2]
    eye /= np.linalg.norm(eye)
    facing = (edge[:,:,:2]@eye).mean(axis=1)/np.linalg.norm(edge[:,:,:2].mean(axis=1),axis=1).clip(.01)
    return uv-.5,edge,tag,facing


def locations(f, row):
    uv,edge,tag,facing = centerlines(f,row)
    pieces = np.maximum(1,np.ceil(np.linalg.norm(uv[:,0]-uv[:,1],axis=1)*2.).astype(int))
    station = np.repeat(np.arange(len(uv)),pieces)
    start = np.repeat(np.cumsum(pieces)-pieces,pieces)
    t = ((np.arange(len(station))+.5-start)/pieces[station])[:,None]
    blend = lambda x:x[station,0]*(1.-t)+x[station,1]*t
    xy = blend(uv)
    z = blend(edge)[:,2]
    x,y = np.rint(xy).astype(int).T
    assert (x>=1).all() and (x<1279).all() and (y>=1).all() and (y<719).all()
    side = facing[station]
    # 第1段の縦材とリング。傾きが小さい左右の縁と、その近くで交差する線を除く。
    lower = (tag[station,0]==0)&(z>=11.-1.e-5)&(z<=35.+1.e-5)
    families = {}
    for flag,title in ((1,'rings'),(2,'rods')):
        mask = (tag[station,1]==flag)&lower
        for sign,label in ((1.,'near'),(-1.,'far')):
            valid = mask&(side*sign>.48)
            avoid = (~mask)|(side*sign<.25)
            plane = np.ones((720,1280),'u1')
            plane[y[avoid],x[avoid]] = 0
            spacing = cv2.distanceTransform(plane,cv2.DIST_L2,5)
            take = valid&(spacing[y,x]>2.5)
            families[title+'_'+label] = xy[take].astype('f')
    # 線材の外で隣の面を照合するための距離。画素の境界を跨ぐ点は1/4画素で測る。
    x0,y0 = int(x.min())-12,int(y.min())-12
    h,w = int(y.max())-y0+13,int(x.max())-x0+13
    assert x0>=0 and y0>=0 and x0+w<=1280 and y0+h<=720
    mask = np.ones((h*4,w*4),'u1')
    u,v = np.rint(4.*(xy-[x0,y0])).astype(int).T
    mask[v,u] = 0
    distance = np.full((720,1280),12.,'f')
    fine = cv2.distanceTransform(mask,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    distance[y0:y0+h,x0:x0+w] = fine[::4,::4]/4.
    return families,distance


def heights(img, points):
    plane = cv2.dilate(luma(img),np.ones((3,3),'u1'))
    result = {}
    for key,xy in points.items():
        # カメラが真正面を通過する間は奥の縦材が隠れる。重なった線を二重に測らない。
        if len(xy)<=20:
            result[key] = None
            continue
        peak = cv2.remap(plane,xy[:,None,:],None,cv2.INTER_LINEAR)
        result[key] = float(np.median(peak))
    for title in ('rings','rods'):
        front,back = result[title+'_near'],result[title+'_far']
        result[title] = front-back if None not in (front,back) else None
    return result
