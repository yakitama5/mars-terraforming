"""対物ガラス通過時の画角端と、月の海が手前へ抜ける間の濃度を上映原画で確認する。"""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import OUT, check, load, sha, inside, name, folder, once
from optics.path import R


def ticket(root,g):
    record=load(inside(root,f'camera/{g}.json'))
    path=inside(root,f'plates/{g}.png')
    check(record['G']==g and record['sha256']==sha(path),f'上映原画の不一致 G{g}')
    shot=record['sources']['moon']
    src=inside(OUT,shot['take'])
    note=inside(src,f'camera/{g}.json')
    check(src.parent==OUT/'Camera' and sha(note)==shot['camera'],f'月の撮影票 G{g}')
    item=load(note)
    check(item['G']==g and item['raw']==shot['raw']==sha(inside(src,f'raw/{g}.png')),f'月の原画 G{g}')
    image=cv.imread(str(path),cv.IMREAD_GRAYSCALE)
    check(image is not None and image.shape==(720,1280),f'画寸 G{g}')
    cam=item['camera']
    e=cam['exposure']
    m=np.asarray(e['matrix'])
    c=np.array((640.-1280*e['shift'][0],360.+1280*e['shift'][1]))
    f=e['focal']*1280./e['sensor']
    return image,(m[:3,3],m[:3,:3],c,np.array((f,-f))),record['sha256'],cam['sun']


def strip(image,g):
    """月縁が上下を横切る3コマ。画角外を端の1行で複製すると縦の変化だけが失われる。"""
    sides=[]
    for part in (image,image[::-1]):
        band=part[:26,549:731].astype('i')
        dy=np.abs(np.diff(band,axis=0))
        dx=np.abs(np.diff(band,axis=1))
        ratio=float(dy.mean()/max(.0001,dx.mean()))
        flat=float((dy<2).mean())
        check(dy.mean()>1.1 and ratio>.5 and flat<.7,f'対物を抜ける月縁の縦筋 G{g}')
        sides.append(dict(vertical=round(float(dy.mean()),4),ratio=round(ratio,5),flat=round(flat,5)))
    return sides


def dark_sea(image):
    """G2315の海の中心を含む最大の連結域。海から離れた衝突孔の陰を含めない。"""
    y,x=np.mgrid[391:702:4,530:1026:4]
    value=image[y,x]
    mask=value<min(118.,np.quantile(value,.24))
    _,labels,stats,_=cv.connectedComponentsWithStats(mask.astype('uint8'),connectivity=8)
    # 画素 (778,547) に位置する海の中心。位置や面積が崩れた場合は別の暗部で代用しない。
    key=labels[39,62]
    check(key>0,'月の海の中心が明るい')
    sizes=stats[1:,cv.CC_STAT_AREA]
    count=sizes[key-1]
    check(count==sizes.max() and count>=1300 and count>.6*mask.sum(),'月の海を連続した面として見分けられない')
    return np.column_stack((x[labels==key],y[labels==key]))


def patches(image,projection):
    # 地形の実高や影をアルベドそのものと見なさず、半径 R の球上で投影した目安にする。
    origin,rotation,center,focal=projection
    pts=dark_sea(image)
    ray=np.c_[(pts-center)/focal,-np.ones(len(pts))]@rotation.T
    q=ray@origin
    r=np.sum(ray*ray,axis=1)
    d=q*q-r*(origin@origin-R*R)
    check(np.min(d)>0.,'月の縁の外側')
    depth=(-q-np.sqrt(d))/r
    return origin+depth[:,None]*ray


def follow(image,projection,land):
    position,rotation,center,focal=projection
    cam=(land-position)@rotation
    # 画面下端からの俯角はカメラ平面を通過しても連続する。背後は画面に再投影しない。
    front=cam[:,2]<0.
    angle=np.degrees(np.arctan2(-cam[:,1],-cam[:,2]))
    edge=np.degrees(np.arctan((720.-center[1])/-focal[1]))
    offset=angle-edge
    check(np.isfinite(offset).all() and (angle>0.).all(),'月の海の俯角')
    visible=cam[front]
    uv=np.rint(center-visible[:,:2]*focal/visible[:,2:])
    keep=np.logical_and(uv>=0,uv<(1280,720)).all(axis=1)
    x,y=uv[keep].astype(int).T
    return dict(points=len(x),behind=int((~front).sum()),min_below_deg=float(offset.min()),
                median_y=int(np.median(uv[:,1])) if len(uv) else None,
                grey=float(np.median(image[y,x])) if len(x) else None),offset


def advance(g,trace,offset,previous):
    if g<=2320:
        check(trace['behind']==0,f'月の海が画面を抜ける前に背面へ移動 G{g}')
    if g>=2320:
        check(trace['points']==0 and trace['min_below_deg']>0.,f'月の海の退出位置 G{g}')
    if previous is not None:
        step=offset-previous
        check((step>0.).all(),f'月の海の俯角が逆行 G{g}')
        trace['min_advance_deg']=float(step.min())


def run(root):
    edges,notes,tones,light={},{},{},{}
    for g in [2307,2308,2309,*range(2315,2322)]:
        image,projection,notes[g],light[g]=ticket(root,g)
        if g<2315:
            edges[g]=strip(image,g)
            continue
        grey=cv.GaussianBlur(image,(0,0),8.)
        if g==2315:
            land=patches(grey,projection)
            previous=None
        tones[g],offset=follow(grey,projection,land)
        advance(g,tones[g],offset,previous)
        previous=offset
    check(tones[2315]['points']==len(land),'月の海の追跡開始位置')
    for g in range(2316,2321):
        a,b=tones[g-1],tones[g]
        check(a['points']>=b['points'] and a['median_y']<b['median_y'],f'月の海の逆行 G{g}')
        if b['points']>0:
            check(b['grey']<tones[2315]['grey']+14.,f'海が白く抜けた G{g}')
    return dict(records=notes,edge=edges,sun_deg=light,reference_radius_km=R,maria=tones)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('printing',type=name)
    root=folder('Print',cli.parse_args().printing)
    result=run(root)
    once(inside(root,'limb.json'),result)
    print(len(result['edge']),[r['points'] for r in result['maria'].values()])
