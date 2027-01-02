"""月面の撮影票と上映原画を照合し、地平線、陰影、最接近の位置と速度を残す。"""
import argparse
import math
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import OUT, check, load, sha, inside, name, folder, once, scene_number
from optics.path import R
from optics.basins import check_flight, BASINS


def framing(cam):
    """三つの環壁の設計円を露光時の画面へ射影する。隆起・影・欠けは含まない。"""
    exposure=cam['exposure']
    pose=np.asarray(exposure['matrix'])
    offset=np.asarray(exposure['shift'])*(-1280.,1280.)+(640.,360.)
    f=1280.*exposure['focal']/exposure['sensor']
    angle=np.arange(240)*(math.tau/240.)
    report={}
    for label,index in (('foreground',4),('terrace',0),('far',1)):
        x,y,r,_,_=BASINS[index]
        u=x+r*np.cos(angle)
        v=y+r*np.sin(angle)
        points=np.column_stack((u,v,np.sqrt(R**2-u**2-v**2)))
        local=(points-pose[:3,3])@pose[:3,:3]
        check(np.all(local[:,2]<0.),'設計円の一部がカメラの後ろ')
        uv=offset+local[:,:2]*(-f,f)/local[:,2:]
        visible=np.all((uv>=0.)&(uv<(1280.,720.)),axis=1)
        # 投影後の外接矩形の中心は、斜めから見た火口の中心と一致しない。
        floor=(np.array([x,y,math.sqrt(R**2-x*x-y*y)])-pose[:3,3])@pose[:3,:3]
        centre=offset+floor[:2]*(-f,f)/floor[2]
        report[label]=dict(centre_px=centre.round(3).tolist(),north_px=uv[60].round(3).tolist(),
                           south_px=uv[180].round(3).tolist(),size_px=np.ptp(uv,axis=0).round(3).tolist(),
                           bounds_px=[uv.min(axis=0).round(3).tolist(),uv.max(axis=0).round(3).tolist()],
                           on_screen_samples=int(visible.sum()))
    return report


def plate(printing,g):
    card=load(inside(printing,f"camera/{g}.json"))
    shot=card["sources"]["moon"]
    base=inside(OUT,shot['take'])
    check(base.parent==OUT/'Camera' and card['G']==g and (card['cut'],card['F'])==scene_number(g),g)
    source=inside(base,f'camera/{g}.json')
    ticket=load(source)
    raw=inside(base,f'raw/{g}.png')
    dest=inside(printing,f'plates/{g}.png')
    check(ticket['G']==g and sha(source)==shot['camera'] and
          sha(raw)==ticket['raw']==shot['raw'] and sha(dest)==card['sha256'],f'月の原画 G{g}')
    cam=ticket['camera']
    matrix=np.array(cam['exposure']['matrix'])
    position=matrix[:3,3]
    centre=np.asarray(cam['center'])
    axis=centre-position
    origin=np.linalg.norm(position)
    # カメラの後方がローカルZ軸。保存された姿勢と注視点から別々に方位を得る。
    gap=float(np.linalg.norm(position-np.array(cam['location'])))
    distance=float(np.linalg.norm(axis))
    miss=float(np.linalg.norm(axis/distance+matrix[:3,2]))
    check(origin>R and gap<max(.001,origin*1.e-6) and miss<.000025 and
          abs(distance-cam['distance'])<.001+distance*1.e-6,f'月の位置と向き G{g}')
    exposed=cv.imread(str(raw),cv.IMREAD_UNCHANGED)
    image=cv.imread(str(dest))
    check(exposed.shape==(720,1280,4) and image.shape==(720,1280,3),f'月の画寸 G{g}')
    alpha=exposed[:,:,3]
    # 輝度では真っ黒な影と宇宙を区別できない。Cyclesの被覆率から各列の最初の着地を得る。
    mask=alpha>=128
    check(np.all(mask.any(axis=0)),f'地表が届かない列 G{g}')
    edge=mask.argmax(axis=0)
    high=np.percentile(edge,[5,50,95])
    grey=cv.cvtColor(image,cv.COLOR_BGR2GRAY)
    mid=(alpha>250)&(np.arange(720)[:,None]>edge[None,:]+4)
    shade=grey[mid]
    bias=image[:,:,2].astype('i')-image[:,:,0]
    if 'terrain_time' in cam:
        from optics.graze import glide
        check(abs(glide(g)-cam['terrain_time'])<1.e-7,f'地形の飛行時刻 G{g}')
    return dict(take=base.name,terrain_time=cam.get('terrain_time',g),position=position.tolist(),rims=framing(cam),altitude_km=round(float(origin-R),5),
                toward_deg=round(math.degrees(cam['pitch']),4),sun_deg=round(cam['sun'],4),
                direction_error=miss,horizon_px=high.tolist(),land=float(np.mean(mask)),
                shadow_fraction=round(float(np.mean(shade<51)),6),
                grey=np.percentile(shade,[1,10,50,90,99]).tolist(),
                max_r_minus_b=int(np.max(bias[mid])),picture=card['sha256'])


def approach_speed(rows):
    """G2322以降、各列の地平線の中央値が画面の上端から降りてくる速さ。"""
    frames=range(2322,2333)
    check(all(g in rows for g in frames),'月面 降下の記録が足りない')
    y={g:rows[g]['horizon_px'][1] for g in frames}
    dy={g:y[g]-y[g-1] for g in range(2323,2333)}
    peak=max((d,g) for g,d in dy.items())
    accel=max((abs(d-dy[g-1]),g) for g,d in dy.items() if g>2323)
    check(y[2322]<70. and y[2332]>240.,'月面 地平線を追う範囲')
    check(peak[0]<62. and min(dy.values())> -13.,f'月面 地平線の急降下か逆行 {peak}')
    check(accel[0]<26.,f'月面 地平線の加速 G{accel[1]}')
    return dict(step_px=dy,peak_px=list(peak),change_px=list(accel))


def survey(printing,picks):
    rows={}
    for g in picks:
        item=plate(printing,g)
        previous=rows.get(g-1)
        if previous:
            check(item['terrain_time']>previous['terrain_time'],f'低空での逆行 G{g}')
            item['travel_km']=round(math.dist(previous['position'],item['position']),5)
        rows[g]=item
    near=min(rows,key=lambda g:rows[g]['altitude_km'])
    visible=[g for g,p in rows.items() if p['horizon_px'][1]>=36]
    # 720pの標準画角で手前の孔が横500画素以上に拡がる時間を比較する。
    broad=[g for g,p in rows.items() if p['rims']['foreground']['size_px'][0]>=500.]
    # 手前から奥まで三つとも縁が画面内に残る区間と、近景と遠景の相対移動を測る。
    trio=[g for g in broad if g in visible and all(
        p['on_screen_samples']==240 for p in rows[g]['rims'].values())]
    # 奥の二つが残る間に手前の底と奥壁を見せ、前縁だけが画面下を抜ける。
    passing=[]
    for g in broad:
        rims=rows[g]['rims']
        (x0,y0),(x1,y1)=rims['foreground']['bounds_px']
        if (g in visible and 0.<x0<x1<1280. and 0.<y0<720.<y1
                and all(rims[k]['on_screen_samples']==240 for k in ('far','terrace'))):
            passing.append(g)
    def separation(g):
        rims=rows[g]['rims']
        return np.mean(rims['foreground']['bounds_px'],axis=0)-np.mean(rims['far']['bounds_px'],axis=0)
    parallax=None
    if len(trio)>1 and trio==list(range(trio[0],trio[-1]+1)):
        parallax=(separation(trio[-1])-separation(trio[0])).round(2).tolist()
    travel=None
    if len(broad)>1:
        travel=(separation(broad[-1])-separation(broad[0])).round(2).tolist()
    # 環壁の手前側だけが下辺に切れた場合と、中心まで画角を抜けた場合を分ける。
    crossing=[]
    low=[]
    for g in broad:
        rim=rows[g]['rims']['foreground']
        (x0,_),(x1,_)=rim['bounds_px']
        x,y=rim['centre_px']
        u,v=rim['north_px']
        if rim['south_px'][1]>=720.:
            if y>=720.:
                crossing.append(g)
            if 0.<x0<x<x1<1280. and 0.<u<1280. and 0.<v<y<560.:
                low.append(g)
    # 外壁の通過にかける時間と上昇の速度を分けて測る。遠ざかる際に下から
    # 戻る南縁を数え直さないよう、最接近から南縁の投影が最大になるまでに限る。
    wall={g:p['rims']['foreground']['south_px'][1] for g,p in rows.items()}
    crest=max((g for g in rows if g>=near),key=wall.get)
    approach=[g for g,v in wall.items() if near<=g<=crest and 440.<=v<=870.]
    # 視野の拡縮は同じ火口の横幅の対数差。画角の変化と移動を含んだ画面上の量。
    extent={g:p['rims']['foreground']['size_px'][0] for g,p in rows.items()}
    withdraw=[(math.log(extent[g-1]/w),g) for g,w in extent.items()
              if g-1 in extent and g>crest and w>=360.]
    north=[g for g in rows if 2341<=g<=2348 and g-1 in rows and
           rows[g]['position'][1]>rows[g-1]['position'][1]]
    summary=dict(wall_pass=approach,northward=north,exit_log_step=max(withdraw,default=None),
                 floor_visible=low,centre_passage=crossing,nearest=near,foreground_500=broad,altitude_km=rows[near]['altitude_km'],
                 lower_edge=passing,broad_relative_px=travel,
                 three_rims_500=trio,relative_travel_px=parallax,
                 horizon=visible,max_r_minus_b=max(p['max_r_minus_b'] for p in rows.values()))
    return dict(summary=summary,frames={str(k):v for k,v in rows.items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("printing",type=name)
    parser.add_argument("--samples",action='store_true',help="部分試写で撮ったGだけを計測する")
    a=parser.parse_args()
    root=folder('Print',a.printing)
    picks=list(range(2314,2353))
    if a.samples:
        picks=[g for g in picks if inside(root,f'camera/{g}.json').is_file()]
    check(picks,'月面区間の原画がない')
    evidence=survey(root,picks)
    if not a.samples:
        check_flight(evidence['summary'])
        evidence['summary']['arrival']=approach_speed({int(g):r for g,r in evidence['frames'].items()})
    once(root/('horizon_samples.json' if a.samples else 'horizon.json'),evidence)
    print(evidence['summary'])
