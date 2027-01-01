"""月の反射、観測星、指針と灯を無音試写の復号画で追う。"""
import argparse
import math
from pathlib import Path
import subprocess
import sys

import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent.parent/'retake_v9')]
from codec import FF
from clock9 import check, load, save, sha
from film import OUT

LAMP=np.array([-8.14,-.64,4.67])
cv.setNumThreads(1)


def xyz(pose):
    x,y,z=np.cos(pose)
    u,v,w=np.sin(pose)
    return np.array([[y*z,u*v*z-x*w,x*v*z+u*w],
                     [y*w,u*v*w+x*z,x*v*w-u*z],[-v,u*y,x*y]])


def project(direction,view):
    x,y,z=(direction@np.asarray(view['rotation']).reshape(3,3)).T
    k=view['focal']/(-z)
    return np.stack([1280.*view['center'][0]+x*k,720.*view['center'][1]-y*k],axis=-1)


def water(g,image,raw,card):
    """星と鏡像の理論投影位置。熱い色の広がりとは別々に記載する。"""
    h,w=image.shape[:2]
    scale=w/1280.
    view=card['view']
    gx,gy,gz=card['beacon']
    point=np.array([(gx-1280.*view['center'][0])/view['focal'],
                    (720.*view['center'][1]-gy)/view['focal'],-1.])*gz
    beam=np.asarray(view['rotation']).reshape(3,3)@point
    beam[2]=-beam[2]-2.*view['eye'][2]
    mirror=project(beam,view)*scale
    b,v,r=cv.split(image.astype('f'))
    # 水線下に近い領域。艫の窓も入る場合があるので属性抽出とは区別する。
    yy,xx=np.ogrid[:h,:w]
    warm=(v>48.)&(r>86.)&(r>b+22.)&(r>v+10.)&(yy>.717*h)&(xx>.462*w)
    ap=np.maximum(r-b,0.)*warm
    # 舵下の白波では窓の色が青い環境光と混ざる。橙と見なす閾値に届かない
    # 淡い成分は、船尾窓の映り込まない右下の範囲だけを別で積算する。
    pink=np.maximum(r-b,0.)*((yy>.925*h)&(xx>.805*w))
    result=dict(beacon=[gx*scale,gy*scale],mirror=mirror.tolist(),amber_px=int(warm.sum()),
                amber_energy=round(float(ap.sum()/scale**2),2),
                wake_red_minus_blue=round(float(pink.sum()/scale**2),2))
    if ap.sum()>0.:
        result['amber_x']=round(float((ap*xx).sum()/ap.sum()),3)
    if 'navigator' in card:
        top=np.asarray(card['navigator']['star'])
        pos=project(top,view)*scale-.5
        x,y=np.rint(pos).astype('i')
        result['star_pos']=pos.tolist()
        result['star_clear']=False
        if 6<x<w-7 and 6<y<h-7:
            matter=cv.imread(str(raw),cv.IMREAD_UNCHANGED)
            core=1 if w<=640 else 2
            block=matter[y-core:y+core+1,x-core:x+core+1,3]
            patch=v[y-6:y+7,x-6:x+7]
            light=float(np.max(patch[6-core:7+core,6-core:7+core]))
            contrast=light-float(np.median(patch))
            result.update(star_peak=light,star_contrast=contrast,opacity=float(np.mean(block)),
                          star_clear=bool(block[core,core]<63 and contrast>=36. and light>=148.))
    return result


def track_sites():
    """ほやの両脇と前面の帯鉄を、灯台座に直結した3Dの座標として取る。"""
    sites={}
    for key,angles,r,base,span,rise in [
        ('iron',[-22.5,22.5],.0789,.086,.18,.033),
        ('glass',[-42.,-36.,-30.,30.,36.,42.],.069,.085,.181,.034)]:
        phi,z=np.meshgrid(np.deg2rad(angles),np.linspace(.104,.205,47))
        radius=r+rise*np.sin((z-base)*math.pi/span)
        points=LAMP+np.stack([radius*np.cos(phi),radius*np.sin(phi),z],-1)
        sites[key]=points.reshape(-1,3)
    return sites


def trace(image,card,points):
    h,w=image.shape[:2]
    ray=(points-card['deck_local'])@xyz(card['pose']).T
    uv=project(ray,card['view'])*(w/1280.)-.5
    px=uv.astype('f').reshape(1,-1,2)
    return cv.remap(image.astype('f'),px,None,cv.INTER_LINEAR,borderValue=-1024.)[0]


def flicker(track):
    result={}
    for key,records in track.items():
        rows={}
        for g in sorted(records)[1:-1]:
            before,now,after=[records[k]for k in (g-1,g,g+1)]
            good=np.minimum.reduce((before,now,after))>=0.
            if np.count_nonzero(good)<24:
                continue
            # 灯の動き・光量の変化を含む。単発の明滅がある候補時刻を探す。
            error=np.abs(now[good]-.5*(before[good]+after[good]))
            rows[g]=dict(n=int(len(error)),mean=round(float(np.mean(error)),3),
                         p95=round(float(np.percentile(error,95.)),3))
        check(len(rows)>10,key)
        measured=[v['mean'] for v in rows.values()]
        result[key]=dict(first=min(rows),last=max(rows),median=round(float(np.median(measured)),3),
                         worst=sorted(rows,key=lambda g:rows[g]['mean'],reverse=True)[:5],rows=rows)
    return result


def stripe(grey):
    """炎の前で直線状に反射する油膜の候補を、720p換算の高さと明度で記録。"""
    if grey.shape!=(720,1280):
        grey=cv.resize(grey,(1280,720),interpolation=cv.INTER_CUBIC)
    # 炎の中央を横に5分割する。火の舌のような局所的な明部と、同じ高さを
    # 複数列にわたり横切る線を、上下10画素の輝度勾配を除いて区別する。
    y=grey[:264,510:775].reshape(264,5,53).mean(axis=2)
    lift=y[10:-10]-.5*(y[:-20]+y[20:])
    zone=lift[38:242]
    i=int(np.argmax(zone.mean(axis=1)))
    line=zone[i]
    return dict(y720=48+i,mean_delta=round(float(line.mean()),3),
                median_delta=round(float(np.median(line)),3),lit=int(np.count_nonzero(line>=2.)))


def run(folder,proof):
    record=load(proof/'report.json')
    a,b=record['first'],record['last']
    check(a<=1291 and b>=1710,"航海の試写全体を指定")
    reel=proof/f"Sea_G{a}-{b}.mp4"
    decoded=load(proof/'view'/reel.stem/'decode.json')
    check(record['movie']==sha(reel)==decoded['sha256'] and decoded['unique']==b-a+1,"試写の一致")
    w,h=decoded['width'],decoded['height']
    cmd=[*FF,"-threads","3","-i",str(reel),"-map","0:v","-fps_mode","passthrough",
         "-vf","scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24",
         "-filter_threads","2","-f","rawvideo","pipe:1"]
    sites=track_sites()
    tracks={k:{} for k in sites}
    ship,face,burn={}, {}, {}
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for g in range(a,b+1):
            raw=proc.stdout.read(w*h*3)
            check(len(raw)==w*h*3,g)
            frame=np.frombuffer(raw,'uint8').reshape(h,w,3)
            if g<1291:
                continue
            card=load(folder/f'camera/{g}.json')['camera']
            if 1317<=g<=1415:
                ship[g]=water(g,frame,folder/f'raw/{g}.png',card)
            if 1531<=g<=1585 and 'hood'in card:
                vals=dict(hood_y=card['hood'][1]*w/1280.,bail_y=card['bail'][1]*w/1280.)
                act=card.get('navigator',{})
                if 'readout' in act:
                    at=act['readout']
                    vals.update(pointer=(np.array(at['pointer'][:2])*w/1280.).tolist(),
                                finger=(np.array(at['finger'][:2])*w/1280.).tolist(),
                                to_tip_mm=1000.*float(np.linalg.norm(np.subtract(at['index_deck'],at['pointer_deck']))),
                                facing_deg=at['altitude_deg'])
                face[g]=vals
            if 1608<=g<=1710:
                grey=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
                for key,points in sites.items():
                    tracks[key][g]=trace(grey,card,points)
                blue,green,red=cv.split(frame.astype('f'))
                bright=(green>181.)&(red>220.)
                burn[g]=dict(mean_y=round(float(grey.mean()),4),bright_fraction=round(float(bright.mean()),5),
                             clipped_fraction=round(float((grey>=251).mean()),5),
                             green_deeper_than_red=int(np.count_nonzero((green>red+3.)&(green>87.)&(green>blue+8.))))
                if 1658<=g<=1694:
                    burn[g]['stripe']=stripe(grey)
        check(not proc.stdout.read(1),"余剰コマ")
    check(proc.returncode==0,"復号")
    bursts=flicker(tracks)
    flags={k:{n:v for n,v in d.items() if n!='rows'} for k,d in bursts.items()}
    summary=dict(star_clear=[g for g,x in ship.items() if x.get('star_clear')],
                 mirror_out=[g for g,x in ship.items() if x['mirror'][1]>h],
                 flicker=flags,bright_green_max=max(x['green_deeper_than_red'] for x in burn.values()))
    summary['stripes']=[g for g,r in burn.items() if 'stripe' in r and
                        r['stripe']['lit']>=4 and r['stripe']['mean_delta']>3.5]
    if face:
        summary['hood_spare_px']=min((x['hood_y'],g) for g,x in face.items() if 1534<=g<=1571)
    return dict(first=a,last=b,summary=summary,sea=ship,human=face,flame=burn,variations=bursts,
                movie=record['movie'],code=sha(Path(__file__)))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('take')
    cli.add_argument('--proof',default='Proof')
    args=cli.parse_args()
    folder=OUT/'Sea'/args.take
    proof=folder/args.proof
    output=proof/'glints.json'
    check(output.resolve().is_relative_to(OUT/'Sea') and not output.exists(),"明滅の検査先")
    report=run(folder,proof)
    save(output,report)
    print(report['summary'])
