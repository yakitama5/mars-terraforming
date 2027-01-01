"""ガラスの外縁を撮影票から復元し、炎が内外に分かれる区間と縁の可視性を計測。"""
import argparse
import json
import re

import cv2 as cv
import numpy as np
from proof import HOME,inspect,check,save
from review import extremes,spans
from mirror import specular


def projection(card,width):
    exposure=card['exposure']
    optic=np.asarray(card['lens'])
    camera=np.asarray(exposure['matrix'])
    axis=optic[:3,:3]
    p=optic[:3,3]-camera[:3,3]
    length=exposure['focal']/exposure['sensor']*width
    centre=np.array(card['glass'][:2])*width/1280.
    anchor=p@camera[:3,:3]
    anchor=anchor[:2]/-anchor[2]

    def project(u,v,w):
        local=np.column_stack((u,v,w))
        q=(p+local@axis.T)@camera[:3,:3]
        norm=q[:,:2]/-q[:,2:3]-anchor
        return centre+norm*np.array((length,-length))

    n=192
    a=np.linspace(0.,np.pi*2.,n,endpoint=False)
    u=.0392*np.cos(a)
    w=.0392*np.sin(a)
    v=np.ones_like(a)*.002375
    # 丸めた縁は外接する短い円筒で近似。主面からの厚みも残す。
    rings=np.vstack([project(u,v,w),project(u,-v,w)]).astype('f')
    outline=cv.convexHull(rings)[:,0,:]
    r=card['glass'][2]
    focus=exposure['focus']*1000.
    f=exposure['focal']
    blur=f*f/(exposure['stop']*(focus-f))*abs(1000.*r-focus)/(r*1000.)
    return centre,outline,float(blur*width/exposure['sensor'])


def rim(shade,centre,outline):
    # 透明な面と暗い背景が近い明るさでも、周縁の面取りのハイライトを拾う。
    h,w=shade.shape
    side=(np.abs(outline[:,1]-centre[1])<.38*np.ptp(outline[:,1]))
    right=np.roll(outline,-1,axis=0)-np.roll(outline,1,axis=0)
    normals=np.column_stack((right[:,1],-right[:,0]))
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),.00001)
    offsets=np.linspace(-4.8,2.7,17)
    sample=outline[:,None,:]+normals[:,None,:]*offsets[None,:,None]*(w/640.)
    xy=sample.astype('f')
    valid=np.all((xy>1.)&(xy<np.array((w-2.,h-2.))),axis=(1,2))
    if not np.any(valid&side):
        return None
    y=cv.remap(shade,xy[:,:,0],xy[:,:,1],cv.INTER_LINEAR)
    contrast=np.ptp(y[valid&side],axis=1)
    return dict(median=round(float(np.median(contrast)),3),
                bright=round(float(np.mean(contrast>14)),4))


def flame(im,outline,card):
    h,w=im.shape[:2]
    x,y=np.array(card['plume'][:2])*w/1280.
    radius=max(1.,np.ptp(outline[:,0])*.5)
    b,g,r=cv.split(im)
    warm=((r>231)&(g>136)&(b>61)&(r>b*1.07)).astype('uint8')
    mask=np.zeros_like(warm)
    cv.fillConvexPoly(mask,np.rint(outline).astype('int32'),1)
    iy,ix=np.ogrid[:h,:w]
    near=(abs(ix-x)<radius*.284)&(abs(iy-y)<radius*.481)
    kernel=cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5))
    direct=warm*near*(1-cv.dilate(mask,kernel))
    within=warm*cv.erode(mask,kernel)
    def major(a):
        n,_,stats,centres=cv.connectedComponentsWithStats(a,8)
        if n<2:
            return None
        i=1+np.argmax(stats[1:,cv.CC_STAT_AREA])
        left,top,width,height,pixels=[int(v) for v in stats[i]]
        return dict(centre=np.round(centres[i],2).tolist(),width=width,height=height,
                    area=pixels,left=left,top=top)
    real,candle=major(direct),major(within)
    gap=None
    if real and candle and min(real['area'],candle['area'])>=7*w/640.:
        gap=candle['left']-(real['left']+real['width'])
    # 最初に現れる実物は白い蝋の肩。炎の中心高に実像が出るまでは倍率を測らない。
    height_ratio=None
    if gap and gap>0 and real['top']<=y<real['top']+real['height']:
        height_ratio=round(candle['height']/real['height'],4)
    return dict(direct=real,lens=candle,gap_px=gap,height_ratio=height_ratio)


def passage(im,card,*,leaving=False):
    """炎と芯の間の明部。金属の反射、画面の下へ流れる蝋は外す。"""
    h,w=im.shape[:2]
    x,y=np.array(card['plume'][:2])*w/1280.
    iy,ix=np.ogrid[:h,:w]
    b,g,r=cv.split(im)
    # 拡大像から炎が離れる時は蝋肩の白飛びがすぐ下に、水平方向には反射板がある。
    half_x,half_y=(.092,.070) if leaving else (.213,.151)
    crop=(np.abs(ix-x)<w*half_x)&(np.abs(iy-y)<half_y*h)
    hot=crop&(r>229)&(g>134)&(b>54)&(r>b*1.034)
    n,_,stats,centres=cv.connectedComponentsWithStats(hot.astype('uint8'),8)
    if n<2:
        return None
    i=1+np.argmax(stats[1:,cv.CC_STAT_AREA])
    left,_,width,_,area=stats[i]
    if area<.00041*w*h:
        return None
    k=1280./w
    return dict(x=round(float(centres[i,0]*k),2),limits=[round(float(q*k),2)
                for q in (left,left+width)],area=round(float(area*k*k),1))


def trace(im,card):
    """主面上の摺り目に沿い、両脇との明度差を実画から読む。表情の値は操作量。"""
    points=np.asarray(card['streak'],'f')[:,:2]*im.shape[1]/1280.
    steps=points[2:]-points[:-2]
    normals=steps[:,::-1]*np.array([1.,-1.],'f')
    normals/=np.maximum(.0001,np.linalg.norm(normals,axis=1)[:,None])
    shifts=np.array([-3.,-2.,-.5,0.,.5,2.,3.],'f')*im.shape[1]/1280.
    sample=points[1:-1,None,:]+normals[:,None,:]*shifts[None,:,None]-.5
    grey=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
    levels=cv.remap(grey,sample,None,cv.INTER_LINEAR).astype('f')
    sides=np.maximum(np.mean(levels[:,:2],axis=1),np.mean(levels[:,-2:],axis=1))
    delta=np.max(levels[:,2:5],axis=1)-sides
    player=card['performer']
    return dict(shine=round(card['stria'],4),median=round(float(np.median(delta)),2),
                closed=player['blink'],brow=round(player['wonder'],4))


def measure(im,card,g):
    h,w=im.shape[:2]
    c,outline,blur=projection(card,w)
    area=cv.contourArea(outline)
    bounds=np.asarray([[0.,0.],[w,0.],[w,h],[0.,h]],dtype='f')
    visible,_=cv.intersectConvexConvex(outline,bounds)
    result=dict(projected_px=round(area,1),in_frame=round(visible/max(area,.001),4),
                centre=np.round(c,2).tolist(),blur_px=round(blur,3),
                contrast=rim(cv.cvtColor(im,cv.COLOR_BGR2GRAY),c,outline))
    if card.get('streak') and card.get('performer'):
        result['streak']=trace(im,card)
    if 1723<=g<=1744:
        axis=-np.asarray(card['exposure']['matrix'])[:3,2]
        result['yaw_deg']=round(float(np.degrees(np.arctan2(axis[0],axis[1]))),6)
        result['passage']=passage(im,card)
        result['edge_right_720']=round(float(np.max(outline[:,0]))*1280./w,3)
    if 1774<=g<=1781:
        result['emergence']=passage(im,card,leaving=True)
    if 1752<=g<=1855:
        result.update(flame(im,outline,card))
        known='source' in card and 'surface' in card
        result['reflection_possible']=specular(card,w) is not None if known else None
    return result


def inspect_take(folder):
    ids=[int(p.stem) for p in sorted((folder/'camera').glob('[0-9][0-9][0-9][0-9].json'))]
    rows={}
    for g in ids:
        if 1723<=g<=2001:
            im,m=inspect(folder,g)
            check('lens' in m['camera'],f'ガラスの行列はbench.workshopの撮影票が必要 G{g}')
            rows[g]=measure(im,m['camera'],g)
    readable=[g for g,r in rows.items() if (r.get("gap_px") or 0)>0]
    parts={}
    for start,end in ((1758,1785),(1786,1854),(1896,1948),(1977,1992)):
        keys=[g for g in rows if start<=g<=end]
        if not keys:
            continue
        parts[f'G{start}-{end}']=dict(
            count=len(keys), coverage=extremes((g,rows[g]['in_frame']) for g in keys),
            blur_px=extremes((g,rows[g]['blur_px']) for g in keys),
            edge=extremes((g,(rows[g]['contrast'] or {}).get('median')) for g in keys))
    enlarged=[g for g in readable if (rows[g]['height_ratio'] or 0.)>1.]
    first=min((g for g,r in rows.items() if r.get('reflection_possible')),default=None)
    crossing={g:d['passage'] for g,d in rows.items() if 'passage' in d}
    offsets=[(g,abs(a['x']-crossing[g-1]['x'])) for g,a in crossing.items() if a and crossing.get(g-1)]
    # 炎が静止してもレンズの端だけが飛ぶことがある。同じ時刻の指標として比べる。
    rim_steps={g:round(rows[g]['edge_right_720']-rows[g-1]['edge_right_720'],3)
               for g in range(1728,1735) if g in crossing and g-1 in crossing}
    # 正面の本棚がレンズの移動と反対に跳ねないか、横振りの変化も同時に記録する。
    pans={g:round((rows[g]['yaw_deg']-rows[g-1]['yaw_deg']+180.)%360.-180.,6) for g in rim_steps}
    # 引きで面積は連続して縮む。前後の幾何平均と比較し、ガラスの縁に一瞬だけ
    # 飲み込まれる明部を探す。欠測は補間せず lost に残す。
    relative=[(g,round(a['area']/(crossing[g-1]['area']*crossing[g+1]['area'])**.5,5))
              for g,a in crossing.items() if a and crossing.get(g-1) and crossing.get(g+1)]
    exit_flame={g:r['emergence'] for g,r in rows.items() if 'emergence' in r}
    visible=[(g,a['area']) for g,a in exit_flame.items() if a]
    return dict(count=len(rows),spans=spans(rows),separated=spans(readable),
                emergence=dict(sampled=spans(exit_flame),lost=spans(g for g,r in exit_flame.items() if not r),
                               area_720=extremes(visible) if visible else None),
                area_relative=extremes(relative) if relative else None,
                lost=spans(g for g,region in crossing.items() if not region),
                jump_720=extremes(offsets) if offsets else None,
                edge_steps_720=rim_steps,edge_peak_720=extremes(rim_steps.items()),
                yaw_steps_deg=pans,yaw_peak_deg=extremes((g,abs(v)) for g,v in pans.items()),
                enlarged=spans(enlarged),ratio=extremes((g,rows[g]['height_ratio']) for g in enlarged),
                before_reflection=spans(g for g in readable if rows[g]['reflection_possible'] is False
                                        and (first is None or g<first)),
                parts=parts,rows=rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('take',nargs='+')
    args=cli.parse_args()
    for name in args.take:
        check(bool(re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]*',name)),"テイク名")
        report=inspect_take(HOME/name)
        save(HOME/name/'glass.json',report)
        print(name,json.dumps({k:v for k,v in report.items() if k!='rows'},ensure_ascii=False))
